# Warm-up tầng LLM / MLflow

Tài liệu mô tả cơ chế **warm-up tầng LLM** trong `backend`: làm nóng sẵn
**graph**, **xác thực MLflow** và **các prompt từ Prompt Registry**
(`query_understand` + `final_answer`) ngay lúc app khởi động — để request đầu
tiên của user không phải chờ "cold path".

> Cập nhật lần cuối: 2026-12-31
>
> Liên quan: [warmup.MD](../connect_to_lakebase/warmup.MD) (warm-up kết nối &
> token Lakebase — cơ chế song song, chạy ngay trước phần này).

***

## 1. Vấn đề cần giải quyết

Endpoint chat (bọc graph) có nhiều tài nguyên **khởi tạo lazy** — chỉ được tạo ở
lần dùng đầu tiên. Nếu không warm, tất cả dồn vào **request đầu tiên** của user:

1. `build_graph()` — dựng + compile graph LangGraph.
2. `QueryUnderstandClient()` → `PromptRegister.__init__()` → đặt
   `MLFLOW_TRACKING_URI` / `MLFLOW_REGISTRY_URI` (nạp **config/auth của MLflow +
   Databricks SDK**).
3. `MlflowClient().get_prompt_version_by_alias(...)` — **xác thực MLflow** + một
   vòng mạng lên **Prompt Registry** để tải prompt template `query_understand`.
4. Prompt `final_answer` của node `generate_answer` — cũng tải từ Prompt Registry
   (qua `PromptRegister`), nên cũng phát sinh authen MLflow + một vòng mạng.

Hệ quả: **tin nhắn đầu tiên bị chậm rõ rệt** (đặc biệt phần authen MLflow), các
request sau mới nhanh vì đã tái dùng cache. Warm-up dời các chi phí này từ
request đầu của user sang **lúc boot**.

> Ngoài ra `get_gcp_key()` (GCP key cho LiteLLM/Gemini) đã được gọi ngay khi
> import [graph_v2.py](../../../backend/modules/llm/chat_agent/graph_v2.py), nên
> **không cần** warm riêng ở đây.

***

## 2. Cơ chế: `warm_up_llm()`

Nguồn: [warm_up.py](../../../backend/modules/llm/chat_agent/warm_up.py)

Một hàm **đồng bộ (sync)** làm sẵn các đối tượng dùng chung của tầng LLM. Các
bước:

| Bước | Việc xảy ra |
| ---- | ----------- |
| 1 | `build_graph()` → dựng + compile graph, cache lại qua `lru_cache` → request đầu không phải dựng lại |
| 2 | `_load_query_understand_prompt_template()` → khởi tạo `QueryUnderstandClient` → `PromptRegister.__init__()` đặt tracking/registry URI của MLflow |
| 3 | `load_prompt_template()` → tạo `MlflowClient` → **xác thực MLflow** + tải prompt `query_understand` theo alias `production` từ **Prompt Registry** |
| 4 | `_load_final_answer_prompt_template()` → dùng `PromptRegister` tải prompt `final_answer` từ Prompt Registry (MLflow đã authen ở bước 3) |
| 5 | Template được cache lại (`lru_cache` của mỗi node) → request đầu không gọi lại mạng |
| 6 | Log: `Warm-up LLM xong (graph + MLflow + prompt sẵn sàng).` |

### 2.1 Vì sao gọi helper `lru_cache` của chính node

`warm_up_llm()` **cố tình** import và gọi helper `lru_cache` **của chính node**,
chứ không tự tạo `QueryUnderstandClient` mới hay tự load prompt mới:

- [query_understand_node.py](../../../backend/modules/llm/chat_agent/node/query_understand_node.py)
  → `_load_query_understand_prompt_template`
- [generate_answer_node.py](../../../backend/modules/llm/chat_agent/node/generate_answer_node.py)
  → `_load_final_answer_prompt_template`

```python
@lru_cache(maxsize=1)
def _get_query_understand_client() -> QueryUnderstandClient: ...
@lru_cache(maxsize=1)
def _load_query_understand_prompt_template(): ...
@lru_cache(maxsize=1)
def _load_final_answer_prompt_template(): ...
```

Cache này gắn với **module node**. Nếu warm bằng một client/lời gọi mới, cache
của node **vẫn rỗng** → request đầu vẫn phải khởi tạo + gọi MLflow lại. Gọi đúng
helper của node mới "làm nóng" đúng cache mà lúc chạy thật sẽ dùng.

### 2.2 Xác thực MLflow xảy ra ở đâu

`PromptRegister.__init__()` chỉ **khai báo** URI:

```python
mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "databricks"))
mlflow.set_registry_uri(os.getenv("MLFLOW_REGISTRY_URI", "databricks-uc"))
```

**Chưa** xác thực. Việc xác thực thật sự được kích hoạt bởi lời gọi
`get_prompt_version_by_alias(...)` (qua `MlflowClient`) — lúc này Databricks SDK
chạy **auth chain** (biến môi trường / profile / default credentials) để lấy
credential và gọi API MLflow. Vì thế bước 3 chính là bước "authen tới MLflow".

> `load_prompt_template` dùng `MlflowClient` (read-only) thay cho
> `mlflow.genai.load_prompt` vì hàm fluent có side-effect GHI (link prompt với
> run/experiment) nên sẽ bị `PERMISSION_DENIED` khi chỉ có quyền đọc prompt.

***

## 3. Tích hợp vào FastAPI

Nguồn: [main.py](../../../backend/main.py)

Gọi trong `lifespan`, ngay sau warm-up Lakebase:

```python
import asyncio
from modules.llm.chat_agent.warm_up import warm_up_llm


@asynccontextmanager
async def lifespan(app: FastAPI):
    await warm_up()                          # warm-up Lakebase (engine + kết nối + token)
    await asyncio.to_thread(warm_up_llm)     # warm-up LLM (graph + authen MLflow + prompt)
    start_token_refresh()                    # bật thread nền giữ token Lakebase còn hạn
    try:
        yield
    finally:
        stop_token_refresh()
        await dispose_engine()
```

- Chạy **một lần** lúc boot, **trước** khi app nhận request (nhờ `await`).
- `warm_up_llm` là hàm sync → bọc `asyncio.to_thread` để không chặn event loop
  (xem mục 4).

***

## 4. Vì sao dùng `asyncio.to_thread`

- `lifespan` chạy trong **event loop** (1 luồng). Gọi một hàm **blocking** trực
  tiếp sẽ làm **đơ event loop** cho tới khi hàm xong.
- `warm_up_llm` là hàm **sync** và bên trong là **I/O mạng** (authen MLflow, tải
  prompt) → blocking.
- `asyncio.to_thread(fn)` đẩy `fn` sang **thread riêng** của threadpool và trả về
  awaitable; `await` để **đợi warm xong** mà event loop vẫn rảnh.

> Khác với `await warm_up()` (Lakebase): hàm đó là `async def` dùng driver DB
> async nên tự await được, **không** cần `to_thread`.

***

## 5. Hành vi khi lỗi

`warm_up_llm()` **nuốt exception** có chủ đích (giống `warm_up()` của Lakebase):

| Tình huống | Hành vi |
| ---------- | ------- |
| MLflow/Databricks chưa sẵn sàng lúc boot | Log `Warm-up LLM thất bại; app vẫn khởi động.` → app vẫn boot; request sau tự trả lại cold path |
| Lỗi mạng khi tải prompt | Như trên; node sẽ thử lại ở request đầu |

Nguyên tắc: thà app boot được và request sau tự thử lại, hơn là app không lên vì
MLflow tạm thời chưa sẵn sàng.

***

## 6. Log & kiểm chứng

Khi app boot thành công, log sẽ có:

```
Warm-up LLM xong (graph + MLflow + prompt sẵn sàng).
```

- Nếu MLflow lỗi lúc boot: `Warm-up LLM thất bại; app vẫn khởi động.` (kèm
  traceback qua `logger.exception`).

***

## 7. Ghi chú: trace con (autolog) chưa bật

[runner.py](../../../backend/modules/llm/chat_agent/runner.py) mở span gốc bằng
`mlflow.start_span(...)`, và comment có nhắc tới "span con mà autolog sinh ra".
Hiện repo **chưa gọi `mlflow.*.autolog()` ở đâu** → **không có span con** cho
graph/node/LLM.

Nếu muốn trace đầy đủ, cần bật autolog **một lần lúc boot** (không phải mỗi
request) — flavor tương ứng (langchain cho graph, litellm cho LLM), cùng việc
set experiment. Đây là việc bổ sung **ngoài phạm vi** của `warm_up_llm` hiện tại
(hiện chỉ lo graph + authen MLflow + prompt).
