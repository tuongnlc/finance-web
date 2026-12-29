# Kết nối Lakebase Postgres từ backend

Tài liệu mô tả cách `finance-web` kết nối tới **Lakebase Postgres** (managed
Postgres của Databricks) bằng **OAuth role + psycopg (psycopg3) + SQLAlchemy
async + connection pooling**, xác thực **bằng service principal**.

> Cập nhật lần cuối: 2026-12-29
>
> Tầng Lakebase dùng **async** (`AsyncEngine` + `AsyncSession`). Mọi route dùng
> DB **phải** khai báo `async def`.

***

## 1. Tổng quan kiến trúc

```
FastAPI (repo)
   │
   ├─ shared/infrastructure/lakebase/engine.py   -> SQLAlchemy AsyncEngine (+ pool, token rotation)
   ├─ shared/infrastructure/lakebase/session.py  -> async_sessionmaker + FastAPI dependency
   │
   ├─ utils/databricks_client.py  -> WorkspaceClient singleton (auth = service principal)
   ├─ utils/token_cache.py        -> CachedCredential (cache token + auto refresh)
   └─ utils/time_utils.py         -> to_epoch() chuẩn hoá thời điểm hết hạn token
   │
   ▼
PgBouncer (managed, hostname thêm "-pooler")  ->  Lakebase Postgres
```

Điểm cốt lõi: token OAuth của Databricks **chỉ sống 1 giờ**, nên không thể để
token cố định trong connection string. Engine gắn một event `do_connect` để nạp
token mới cho **mỗi kết nối vật lý**, qua cache để tránh gọi API thừa.

***

## 2. Điều kiện tiên quyết

### 2.1 Service principal + OAuth role

1. Tạo (hoặc dùng sẵn) một **service principal** trong workspace Databricks.
   Lấy **application ID** (UUID) — đây chính là giá trị `PGUSER` và
   `DATABRICKS_CLIENT_ID`.
2. Sinh **client secret** cho SP (OAuth M2M) — dùng cho biến `DATABRICKS_CLIENT_SECRET`.
3. Tạo **Postgres OAuth role** cho SP trong Lakebase (chạy 1 lần):

```bash
databricks postgres create-role projects/<project-id>/branches/<branch-id> \
  --role-id <application-id-cua-SP> \
  --json '{"spec": {"identity_type": "SERVICE_PRINCIPAL", "postgres_role": "<application-id-cua-SP>", "auth_method": "LAKEBASE_OAUTH_V1"}}'
```

> ⚠️ **Danh tính xác thực phải TRÙNG `PGUSER`.** Nếu auth bằng SP thì
> `PGUSER` = application ID của SP, KHÔNG phải email user. Đây là nguyên nhân
> phổ biến nhất của lỗi `OAuth: User is not authorized`.

### 2.2 Connection pooling (PgBouncer)

Databricks quản lý sẵn PgBouncer ở chế độ **transaction mode**:

1. Bật toggle connection pooling trong Lakebase UI.
2. Thêm hậu tố `-pooler` vào hostname compute.

Ví dụ: `ep-ancient-pine-xxxx.database.us-east-2.cloud.databricks.com`
→ `ep-ancient-pine-xxxx-pooler.database.us-east-2.cloud.databricks.com`.

Vì PgBouncer đã pool ở phía server, **pool phía app nên nhỏ** (mặc định 5).

***

## 3. Biến môi trường

Đặt trong file `.env` ở gốc repo (khi chạy local) hoặc trong `app.yaml`
(khi chạy trên Databricks Apps).

| Biến                       | Bắt buộc  | Mô tả                                                                                                                      |
| -------------------------- | --------- | -------------------------------------------------------------------------------------------------------------------------- |
| `LAKEBASE_ENDPOINT`        | ✅         | Resource path đầy đủ để sinh credential, dạng `projects/<id>/branches/<id>/endpoints/<id>`. **KHÔNG phải** connection URL. |
| `PGHOST`                   | ✅         | Hostname compute (thêm `-pooler` nếu bật pooling).                                                                         |
| `PGUSER`                   | ✅         | Application ID của service principal (UUID).                                                                               |
| `PGPORT`                   | ➖         | Cổng, mặc định `5432`.                                                                                                     |
| `PGDATABASE`               | ➖         | Tên database, mặc định `databricks_postgres`.                                                                              |
| `DATABRICKS_HOST`          | ✅ (local) | Workspace URL, ví dụ `https://dbc-xxxx.cloud.databricks.com`.                                                              |
| `DATABRICKS_CLIENT_ID`     | ✅ (local) | = application ID của SP.                                                                                                   |
| `DATABRICKS_CLIENT_SECRET` | ✅ (local) | Client secret (OAuth M2M) của SP.                                                                                          |
| `LAKEBASE_POOL_SIZE`       | ➖         | Số kết nối pool phía app, mặc định `5`.                                                                                    |
| `LAKEBASE_MAX_OVERFLOW`    | ➖         | Số kết nối vượt pool, mặc định `5`.                                                                                        |

Ví dụ `.env` khi chạy local:

```dotenv
LAKEBASE_ENDPOINT=projects/finance-2026/branches/production/endpoints/primary
PGHOST=ep-ancient-pine-d8w8ldyd-pooler.database.us-east-2.cloud.databricks.com
PGUSER=e22af5bd-c6ea-49a8-8115-25035ab9858c
PGPORT=5432
PGDATABASE=databricks_postgres

# --- Xác thực Databricks bằng service principal (chạy local) ---
DATABRICKS_HOST=https://dbc-a4257ab8-9fcb.cloud.databricks.com
DATABRICKS_CLIENT_ID=e22af5bd-c6ea-49a8-8115-25035ab9858c
DATABRICKS_CLIENT_SECRET=<client-secret-cua-SP>
```

> Trên **Databricks Apps** không cần 3 biến `DATABRICKS_*`: SDK tự dùng service
> principal của app.

***

## 4. Xác thực dùng service principal

Nguồn: [databricks\_client.py](../../../backend/utils/databricks_client.py)

`get_workspace_client()` tạo `WorkspaceClient` **tường minh**:

- **Local** (có `DATABRICKS_CLIENT_ID` + `DATABRICKS_CLIENT_SECRET`):
  `WorkspaceClient(config=Config(auth_type="oauth-m2m", ...))` → khóa cứng
  OAuth M2M, **không thể** rơi về profile user của Databricks CLI.
- **Databricks Apps** (không có client secret): để SDK tự lấy SP của app.

Đây là lý do server **luôn** xác thực bằng SP ở cả hai môi trường.

***

## 5. Cấu trúc code

### 5.1 `utils/` — tiện ích dùng chung (generic)

| File                                                                 | Vai trò                                                                                       |
| -------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| [databricks\_client.py](../../../backend/utils/databricks_client.py) | Singleton `WorkspaceClient` (auth = SP).                                                      |
| [token\_cache.py](../../../backend/utils/token_cache.py)             | `CachedCredential`: cache credential + tự refresh khi sắp hết hạn (margin 120s), thread-safe. |
| [time\_utils.py](../../../backend/utils/time_utils.py)               | `to_epoch()`: chuẩn hoá `expire_time` về Unix timestamp.                                      |

**Vì sao cần `time_utils.py`?** `credential.expire_time` của Databricks SDK là
`google.protobuf.timestamp_pb2.Timestamp` (**không phải** `datetime`), không có
method `.timestamp()`. Phải đọc bằng `.ToSeconds()`. Hàm `to_epoch()` xử lý
nhiều kiểu dữ liệu khác nhau để tầng trên không phải quan tâm chi tiết đó.

### 5.2 `shared/infrastructure/lakebase/` — đặc thù Lakebase

| File                                                                     | Vai trò                                                                                           |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------- |
| [engine.py](../../../backend/shared/infrastructure/lakebase/engine.py)   | Tạo/quản lý SQLAlchemy **AsyncEngine**: pool, `do_connect` gắn token, `get_engine()` / `dispose_engine()`. |
| [session.py](../../../backend/shared/infrastructure/lakebase/session.py) | `async_sessionmaker` + FastAPI dependency `get_session()` (async).                                |

**`engine.py`** — điểm quan trọng:

- `create_async_engine` với driver `postgresql+psycopg` (psycopg3, chế độ async),
  `query={"sslmode": "require"}`.
- `pool_pre_ping=True` (phát hiện kết nối chết), `pool_recycle=1800`.
- `_credential = CachedCredential(_fetch_credential)` — cache token dùng chung.
- Event `do_connect` (đăng ký trên `engine.sync_engine` vì đây là async engine):
  gán `cparams["password"] = _credential.get()` **trước mỗi kết nối vật lý** →
  luôn dùng token còn hạn.
- `get_engine()` tạo 1 lần (thread-safe, **sync**); `dispose_engine()` là
  **`async`** — phải `await` khi shutdown.

**`session.py`** — tách khỏi engine để tầng truy vấn chỉ phụ thuộc session. Dùng
`async_sessionmaker`, trả về `AsyncSession`. Tự "gắn lại" factory nếu Engine bị
tạo mới (sau `await dispose_engine()`).

> **Dependency**: async SQLAlchemy cần `greenlet`, nên khai báo
> `sqlalchemy[asyncio]` (ở `requirements.txt` và `backend/pyproject.toml`).

***

## 6. Luồng hoạt động

### 6.1 Quan hệ giữa Engine và Session

Đây là hai khái niệm khác tầng, **không** thay thế nhau:

| | AsyncEngine ([engine.py](../../../backend/shared/infrastructure/lakebase/engine.py)) | AsyncSession ([session.py](../../../backend/shared/infrastructure/lakebase/session.py)) |
|---|---|---|
| Bản chất | Quản lý **connection pool** + cấu hình kết nối (URL, sslmode, token) | Một **đơn vị làm việc** (unit of work) với DB |
| Vòng đời | **Toàn app** — tạo 1 lần (`get_engine`), chết lúc shutdown (`await dispose_engine`) | **Mỗi request** — mở ra rồi đóng ngay (`get_session`) |
| Số lượng | 1 Engine dùng chung | N session song song (mỗi request 1 cái) |
| Nắm giữ | Các **kết nối vật lý** (TCP/TLS tới PgBouncer) | Chỉ là "con trỏ" tới 1 kết nối **mượn tạm** từ pool |
| Liên quan token OAuth | ✅ Có — event `do_connect` gắn token cho mỗi kết nối vật lý | ➖ Không — cứ dùng kết nối Engine đưa |

Ẩn dụ: **Engine = cái hồ chứa kết nối (sống lâu, 1 cái); Session = cái gàu múc
nước từ hồ (sống ngắn, mỗi request 1 cái), múc xong đổ lại hồ.**

Quan hệ trong code là **một chiều** — Session phụ thuộc Engine, không ngược lại:

```
Depends(get_session)  ──►  _get_session_factory()  ──►  get_engine()  ──►  AsyncEngine (pool)
     │                                                          │
     ▼                                                          ▼
AsyncSession  ──(khi query đầu tiên)──► mượn 1 Connection từ pool
     │                                                          │
     ▼                                                          ▼
await session.close()  ──► trả Connection về pool (KHÔNG đóng kết nối vật lý)
```

Vài điểm cốt lõi:

1. `async_sessionmaker(bind=engine)` chỉ tạo "vỏ" Session — **chưa** kết nối gì.
2. **Lazy**: tới query đầu tiên, Session mới mượn Connection từ pool; đó cũng
   là lúc event `do_connect` chạy để nạp token.
3. `await session.close()` **không** đóng kết nối vật lý — chỉ **trả về pool**
   để tái dùng. Đó là lý do cần `pool_pre_ping` + token rotation (kết nối sống
   lâu hơn một token).
4. Nếu gọi `await dispose_engine()`, Engine cũ chết; `session.py` tự **gắn lại**
   factory sang Engine mới (so sánh `_bound_engine is not engine`), nếu không
   session sẽ trỏ vào Engine đã bị dispose.

### 6.2 Ví dụ thực tế

Ví dụ: **POST `/api/transactions`** ghi một dòng vào Postgres.

```python
# backend/main.py
from fastapi import Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from shared.infrastructure.lakebase.session import get_session


@app.post("/api/transactions")
async def create_transaction(payload: dict, session: AsyncSession = Depends(get_session)):
    await session.execute(
        text("INSERT INTO transactions (amount, category) VALUES (:a, :c)"),
        {"a": payload["amount"], "c": payload["category"]},
    )
    await session.commit()    # chốt transaction
    return {"status": "ok"}
```

> Route **phải** là `async def` — route sync sẽ không chạy được async dependency.

#### Request ĐẦU TIÊN (sau khi app start)

| Bước | Xảy ra | Ở đâu |
|---|---|---|
| 1 | FastAPI resolve `Depends(get_session)` → `get_session()` chạy | [session.py](../../../backend/shared/infrastructure/lakebase/session.py) |
| 2 | `_get_session_factory()` gọi `get_engine()` → **tạo AsyncEngine** + đăng ký event `do_connect` | [engine.py](../../../backend/shared/infrastructure/lakebase/engine.py) |
| 3 | `async_sessionmaker(bind=engine)` → tạo **AsyncSession rỗng** (chưa kết nối DB) | session.py |
| 4 | Route chạy `await session.execute(...)` → cần Connection → **pool đang rỗng** → tạo kết nối **vật lý mới** | SQLAlchemy |
| 5 | Event `do_connect` bắn → `_credential.get()` → cache rỗng → gọi **`generate_database_credential()`** (Databricks API) lấy token 1h | engine.py |
| 6 | `cparams["password"] = <token>` → psycopg mở TCP/TLS tới **PgBouncer** → PgBouncer mở kết nối tới Postgres | psycopg3 |
| 7 | Câu `INSERT` chạy (SQLAlchemy auto-begin transaction) | Postgres |
| 8 | `await session.commit()` → gửi `COMMIT` → dữ liệu bền vững | Postgres |
| 9 | Trả response `{"status": "ok"}` | FastAPI |
| 10 | `finally: await session.close()` → **Connection trả về pool** (kết nối vẫn mở), Session bị bỏ | session.py |

#### Request THỨ HAI (vài giây sau)

| Bước | Xảy ra |
|---|---|
| 1–3 | Giống trên, nhưng Engine **đã có sẵn** → `get_engine()` trả luôn, **không** tạo lại |
| 4 | `await session.execute(...)` → pool **còn kết nối** → lấy ra dùng lại |
| 5 | `pool_pre_ping` chạy ping nhẹ để chắc kết nối còn sống |
| 6 | Event `do_connect` **KHÔNG** bắn (không tạo kết nối mới) → **KHÔNG** gọi API Databricks, **KHÔNG** sinh token |
| 7–10 | `INSERT`, `COMMIT`, trả response, trả Connection về pool |

Tức: **API Databricks sinh token chỉ bị gọi khi tạo kết nối vật lý mới**, không
phải mỗi request. Token còn hạn thì `CachedCredential` trả luôn khỏi mạng.

#### Khi token hết hạn (quá 1h) mà kết nối cũ vẫn dùng lại

`pool_recycle=1800` (30 phút) → kết nối bị tái tạo định kỳ **trước** khi token
hết hạn; khi tạo lại, `do_connect` bắn, cache thấy token sắp hết → sinh token
mới. Nên thực tế không bao giờ dùng token đã hết hạn.

#### Nếu `INSERT` lỗi (exception)

SQLAlchemy **rollback** transaction đó, request trả lỗi 500. `finally: await
session.close()` vẫn chạy → Connection trả về pool (đã rollback sạch).

#### Những điều KHÔNG xảy ra (dễ hiểu nhầm)

- ❌ Session **không** tạo kết nối mới mỗi request — kết nối lấy từ pool.
- ❌ `await session.close()` **không** đóng kết nối TCP — chỉ trả về pool.
- ❌ Token **không** sinh mỗi request — chỉ khi tạo kết nối vật lý mới.
- ❌ Engine **không** tạo lại mỗi request — 1 Engine dùng chung cả vòng đời app.

### 6.3 Sơ đồ luồng đầy đủ

```
_request_ vào FastAPI
   │
   ▼
Depends(get_session)  ──►  _get_session_factory()     (vỏ AsyncSession, chưa kết nối)
   │                            │
   │                            └──► get_engine()  ──(lần đầu)──►  create_async_engine(...)
   │                                                                + đăng ký event do_connect
   ▼
await session.execute(...)   (query đầu tiên)
   │
   ▼
AsyncSession mượn 1 Connection từ pool  ──►  do_connect event
                                                  │
                                                  ▼
                                  _credential.get()  ──(token sắp hết hạn?)──►  generate_database_credential()
                                                  │
                                                  ▼
                                  password = <token>  ──►  psycopg kết nối qua PgBouncer
   │
   ▼
_request_ xong  ──►  await session.close()  ──►  Connection trả về pool (giữ lại để tái dùng)
```

***

## 7. Test connection

Script chỉ để test: [test\_conenction.py](../../../backend/shared/infrastructure/lakebase/test_conenction.py)

Chạy từ thư mục `backend/`:

```bash
./.venv/bin/python shared/infrastructure/lakebase/test_conenction.py
```

Script sẽ: (1) nạp `.env`; (2) sinh OAuth token + in danh tính xác thực;
(3) `asyncio.run(...)` mở kết nối Postgres và chạy `SELECT current_user`,
`SELECT version()`.

Kết quả mong đợi khi OK:

```
[1/2] Danh tính xác thực: e22af5bd-...  @  https://dbc-...
[1/2] Sinh OAuth token OK — hết hạn: ...
[2/2] Kết nối Postgres OK — current_user = e22af5bd-...
=> KẾT NỐI LAKEBASE THÀNH CÔNG
```

> Dòng danh tính xác thực **phải** là application ID của SP (khớp `PGUSER`).

***

## 8. Tích hợp vào FastAPI

Dùng làm dependency trong route — route **phải** `async def`:

```python
from fastapi import Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from shared.infrastructure.lakebase.session import get_session


@app.get("/api/db-check")
async def db_check(session: AsyncSession = Depends(get_session)):
    result = await session.execute(text("SELECT current_user"))
    return {"current_user": result.scalar_one()}
```

Giải phóng pool khi app shutdown (trong `lifespan` của `main.py`) — nhớ `await`:

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from shared.infrastructure.lakebase.engine import dispose_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await dispose_engine()


app = FastAPI(lifespan=lifespan)
```

***

## 9. Troubleshooting

| Lỗi                                 | Nguyên nhân                                                                 | Cách sửa                                                                                                                         |
| ----------------------------------- | --------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `OAuth: User is not authorized`     | Danh tính xác thực ≠ `PGUSER` (thường auth bằng user nhưng `PGUSER` là SP). | Chắc chắn có `DATABRICKS_CLIENT_ID` + `DATABRICKS_CLIENT_SECRET`; `PGUSER` = application ID của SP; đã tạo Postgres role cho SP. |
| `password authentication failed`    | Token hết hạn hoặc `PGUSER` sai.                                            | Kiểm tra `PGUSER`, chạy lại script test.                                                                                         |
| Auth rơi về email user              | Thiếu `DATABRICKS_CLIENT_SECRET`.                                           | Điền client secret của SP vào `.env`.                                                                                            |
| Không kết nối được host             | Chưa bật pooler / sai hostname.                                             | Bật connection pooling, thêm `-pooler` vào `PGHOST`.                                                                             |
| `ModuleNotFoundError: shared/utils` | Chạy script sai thư mục.                                                    | Chạy từ `backend/` (script tự thêm `backend/` vào `sys.path`).                                                                   |
| `ImportError: ... requires 'greenlet'` | Cài `sqlalchemy` thiếu extra async.                                      | Cài `sqlalchemy[asyncio]>=2.0` (hoặc `uv pip install "sqlalchemy[asyncio]>=2.0"`).                                              |
| Route sync không chạy được async dependency | Khai báo `def` thay vì `async def`. | Đổi route dùng DB sang `async def`.                                                                                      |
