# Warm-up kết nối & token Lakebase

Tài liệu mô tả cơ chế **warm-up** trong `backend`: làm nóng sẵn Engine + kết nối
+ OAuth token **ngay lúc app khởi động**, đồng thời giữ token luôn còn hạn bằng
một **thread nền** — để tin nhắn đầu tiên của user không phải chờ "cold path".

> Cập nhật lần cuối: 2026-12-31
>
> Liên quan: [connect_to_lakebase.MD](./connect_to_lakebase.MD) (cách kết nối
> Lakebase nói chung).

***

## 1. Vấn đề cần giải quyết

Token OAuth của Databricks **chỉ sống 1 giờ**. Ở request đầu tiên sau khi app
boot, ba việc nặng **dồn vào một chỗ**:

1. Tạo `AsyncEngine` (lần đầu).
2. Mở **kết nối vật lý đầu tiên** tới Lakebase (pool đang rỗng).
3. Sinh **OAuth token** — gồm tạo `WorkspaceClient` + gọi API
   `postgres.generate_database_credential()` tới control plane Databricks
   (round trip mạng).

Hệ quả: **tin nhắn đầu tiên của user bị chậm rõ rệt**, các request sau mới nhanh
(vì đã tái dùng pool + token cache). Nếu chỉ warm-up một lần lúc boot thì token
sẽ hết hạn sau 1 giờ và **không có gì tự lấy lại** — nên cần thêm cơ chế làm mới
định kỳ.

***

## 2. Cơ chế gồm hai phần

| Cơ chế | Hàm | Vai trò | Tần suất |
| ------ | --- | ------- | -------- |
| **Warm-up** | `warm_up()` | Dời cold path (tạo engine + mở kết nối + sinh token) từ request đầu của user sang lúc boot | **1 lần** lúc start |
| **Token rotation** | `start_token_refresh()` / `stop_token_refresh()` | Thread nền giữ token luôn còn hạn, không phụ thuộc traffic | Mỗi `interval` |

Hai cơ chế **bù nhau**: warm-up lo *kết nối/token ban đầu*, thread nền lo *token
theo thời gian*. Warm-up **không** tự làm mới token về sau.

### 2.1 `warm_up()` — one-shot lúc boot

Nguồn: [engine.py](../../../backend/shared/infrastructure/lakebase/engine.py)

Các bước:

| Bước | Việc xảy ra |
| ---- | ----------- |
| 1 | `get_engine()` → tạo `AsyncEngine` lần đầu (chỉ cấu hình, **chưa** kết nối) |
| 2 | `async with engine.connect()` → pool rỗng → tạo **kết nối vật lý đầu tiên** |
| 3 | Kết nối vật lý kích hoạt event `do_connect` → `_credential.get()` → cache rỗng → chạy `_fetch_credential()` → **sinh OAuth token** và cache lại |
| 4 | `await conn.execute(text("SELECT 1"))` → round-trip thật tới Postgres để xác nhận kết nối dùng được |
| 5 | Ra khỏi `async with` → connection **trả về pool (không đóng)** → pool đã "ấm" cho request sau |
| 6 | Log: `Warm-up Lakebase xong (engine + kết nối + token sẵn sàng).` |

### 2.2 `start_token_refresh()` — thread nền

Thread tên `lakebase-token-refresh` (daemon) chạy vòng lặp
`_refresh_loop(interval_seconds)`:

- Ngủ `interval_seconds` (bằng `Event.wait`, không tốn CPU khi ngủ).
- Thức dậy gọi `_credential.get()`. Hàm này **chỉ thực sự sinh token** khi còn
  ít hơn `margin` là hết hạn (`now >= expiry - margin`); các lần khác chỉ đọc
  cache nên rất nhẹ.
- Nếu gọi thất bại → log lại, thử tiếp ở chu kỳ sau.

Nhờ vậy token được làm mới **chủ động, không cần user gửi tin nhắn**.

> Lưới an toàn phụ: event `do_connect` cũng gọi `_credential.get()` mỗi khi tạo
> kết nối vật lý mới. Nhưng vì pool tái dùng connection, **không đảm bảo mọi
> request** đều tạo kết nối mới → vẫn cần thread nền làm chính.

***

## 3. Cấu hình & ràng buộc

Hai hằng số trong [engine.py](../../../backend/shared/infrastructure/lakebase/engine.py):

```python
# Khoảng thời gian giữa các lần kiểm tra token ở thread nền (giây).
DEFAULT_TOKEN_REFRESH_INTERVAL_SECONDS = 3300  # 55 phút

# Làm mới token khi còn ít hơn ngưỡng này là hết hạn (giây).
TOKEN_REFRESH_MARGIN_SECONDS = 600
```

`_credential = CachedCredential(_fetch_credential, margin_seconds=TOKEN_REFRESH_MARGIN_SECONDS)`

### Ràng buộc quan trọng

```
margin >= vòng_đời_token - interval
```

Với token sống **3600s** và `interval = 3300s` → cần `margin >= 300`; đang đặt
`600` cho dư.

**Vì sao:** thread chỉ thức ở các mốc `k * interval` (…, 3300, 6600, …). Cache
chỉ refresh khi `now >= expiry - margin`. Nếu `margin` quá nhỏ để cửa sổ trigger
rơi trúng một mốc thức, refresh sẽ **trễ sang mốc kế tiếp — lúc token đã hết
hạn** → có "khe mù" token hết hạn.

> ⚠️ **55 phút là sát trần.** Khoảng đệm thực tế chỉ ~`vòng_đời - interval =
> 300s (5 phút)`. Nếu Databricks rút ngắn thời gian sống token xuống dưới
> `interval + margin` (3900s) thì cấu hình này sẽ có khe mù → phải **giảm
> `interval`** hoặc **tăng `margin`**.

### Vòng đời token (timeline)

```
t=0      token cấp, hết hạn t=3600
t=3300   thread thức → 3300 >= 3600-600 → REFRESH (token mới hết hạn t=6900)
t=6600   thread thức → 6600 >= 6900-600 → REFRESH (token mới hết hạn t=10200)
...
→ làm mới đều đặn mỗi 3300s, mỗi lần refresh cách hạn cũ ~300s
```

***

## 4. Tích hợp vào FastAPI

Nguồn: [main.py](../../../backend/main.py)

Bật/tắt trong `lifespan`:

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from shared.infrastructure.lakebase.engine import (
    dispose_engine,
    start_token_refresh,
    stop_token_refresh,
    warm_up,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await warm_up()             # làm nóng engine + kết nối + token
    start_token_refresh()       # bật thread nền giữ token còn hạn
    try:
        yield
    finally:
        stop_token_refresh()    # dừng thread nền
        await dispose_engine()  # đóng pool (nhớ await)


app = FastAPI(title="...", lifespan=lifespan)
```

Thứ tự **start**: `warm_up()` → `start_token_refresh()` (warm-up trước để token
có sẵn, thread nền lo phần sau).
Thứ tự **shutdown**: `stop_token_refresh()` → `dispose_engine()` (dừng thread
trước khi đóng pool).

***

## 5. Resource

| Thành phần | Tiêu hao |
| ---------- | -------- |
| Thread nền | 1 thread duy nhất, ngủ gần như toàn thời gian (`Event.wait`) → CPU ≈ 0 |
| Số lần thức | 1 lần / 55 phút (~26/ngày) |
| Gọi API Databricks | ~26/ngày (chỉ khi token sắp hết hạn) |
| RAM | ~vài chục KB stack; không đáng kể so với pool (tối đa 10 connection) |

`start_token_refresh()` gọi nhiều lần cũng an toàn — có guard, chỉ tối đa **một**
thread chạy. `daemon=True` nên thread không giữ process sống khi shutdown.

***

## 6. Log & kiểm chứng

Khi app boot thành công, log sẽ có:

```
Đã làm mới OAuth token Lakebase, hết hạn lúc ...
Warm-up Lakebase xong (engine + kết nối + token sẵn sàng).
Đã bật thread làm mới token Lakebase nền (mỗi 3300.0s).
```

- **Request đầu tiên của user KHÔNG** còn xuất hiện dòng `Đã làm mới OAuth token
  Lakebase ...` → chứng tỏ token đã có sẵn từ warm-up.
- Sau mỗi ~55 phút sẽ thấy thread nền in lại dòng `Đã làm mới OAuth token
  Lakebase ...`.
- Khi shutdown: `Đã dừng thread làm mới token Lakebase.`

***

## 7. Hành vi khi lỗi

| Tình huống | Hành vi |
| ---------- | ------- |
| DB/Databricks chưa sẵn sàng lúc boot | `warm_up()` **nuốt exception** + log `Warm-up Lakebase thất bại; app vẫn khởi động.` → app vẫn boot; request sau tự trả lại cold path |
| Thread nền làm mới token thất bại | Log exception, **thử lại ở chu kỳ kế tiếp** (sau `interval`) |
| Refresh thất bại nhiều lần liên tiếp | Có thể có khe dùng token hết hạn → theo dõi log |

`warm_up()` chịu lỗi có chủ đích: thà app boot được và request sau tự thử lại,
hơn là app không lên vì DB tạm thời chưa sẵn sàng.
