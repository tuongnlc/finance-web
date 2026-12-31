# Graph v2 — AI Chatbot (LangGraph)

Tài liệu mô tả **graph v2** trong `backend`: cấu trúc state, các node hiện có,
luồng định tuyến, client gọi LLM, cách graph được dựng/cache và cách nó được
gọi từ API endpoint.

> Cập nhật lần cuối: 2026-12-31
>
> Liên quan: [warm_up.MD](./warm_up.MD) (cơ chế warm-up graph + authen MLflow +
> prompt lúc boot).

***

## 1. Tổng quan

Graph v2 là graph LangGraph điều phối luồng xử lý một câu hỏi của user. Hiện
graph **mới dựng dần**: chỉ gồm node `query_understand` và hàm định tuyến
`route_after_understand`; sau bước này graph kết thúc (`END`). Các node tiếp theo
(`business_financial` / `business_news` / `generate_answer`) sẽ được bổ sung sau.

Nguồn: [graph_v2.py](../../../backend/modules/llm/chat_agent/graph_v2.py)

Luồng hiện tại:

```
START → query_understand → route_after_understand → END
```

Vai trò: nhận câu hỏi → gọi LLM phân loại (query understand) → trả về
`QueryUnderstandResult` (và câu trả lời ngay nếu là câu ngoài phạm vi / chào hỏi).

***

## 2. State

Nguồn: [state.py](../../../backend/modules/llm/chat_agent/state.py)

State là một `TypedDict` tên `ChatState`, các node trả về dict để **tích luỹ** vào
state (merge theo key):

| Key | Kiểu | Ghi chú |
| --- | ---- | ------- |
| `question` | `str` | Câu hỏi gốc của user (Step 1) |
| `chat_historical` | `str` (optional) | Lịch sử hội thoại, serialize sẵn (Step 1) |
| `result` | `QueryUnderstandResult` (optional) | Output của `query_understand` |
| `question_context` | `str` (optional) | Ngữ cảnh lấy từ tool (Step 3.2) |
| `answer` | `str` (optional) | Câu trả lời trả về cho user |

`question` / `chat_historical` là input khi chạy graph; các key còn lại do node
sinh ra.

***

## 3. Node `query_understand`

Nguồn: [query_understand_node.py](../../../backend/modules/llm/chat_agent/node/query_understand_node.py)

Node thực hiện:

- **Step 2** — phân loại câu hỏi, gán nhãn `question_type` (gọi LLM).
- **Step 3.1** — nếu nhãn thuộc `IMMEDIATE_REPLIES` (`irrelevant` / `greeting`)
  thì trả lời user **ngay**, không gọi tool/model.

```python
IMMEDIATE_REPLIES = {"irrelevant": ..., "greeting": ...}
QUERY_UNDERSTAND_MODEL = "gemini/gemini-3.5-flash-lite"
```

- `irrelevant` → xin lỗi, chỉ hỗ trợ câu hỏi tài chính/chứng khoán/thị trường.
- `greeting` → lời chào của trợ lý.

Trả về:

- `{"result": result, "answer": reply}` khi nhãn nằm trong `IMMEDIATE_REPLIES`
  (đã có câu trả lời ngay).
- `{"result": result}` khi cần đi tiếp (vd `business_financial` / `news`).

> `business_financial` và `news` **không** nằm trong `IMMEDIATE_REPLIES` vì đã có
> tool tra cứu riêng ở các bước sau.

### 3.1 Cache trong node

Node dùng `lru_cache` cho các tài nguyên dùng chung:

- `_get_query_understand_client()` — client `QueryUnderstandClient` (tái sử dụng
  kết nối).
- `_get_prompt_template()` — prompt template tải từ MLflow Prompt Registry. Nhờ
  cache, `complete()` không phải load lại prompt mỗi tin nhắn.

Cache này gắn với **module node**; [warm_up.py](../../../backend/modules/llm/chat_agent/warm_up.py)
gọi đúng helper này để "làm nóng" đúng cache lúc boot.

***

## 4. Định tuyến và dựng graph

Nguồn: [graph_v2.py](../../../backend/modules/llm/chat_agent/graph_v2.py)

```python
@lru_cache(maxsize=1)
def build_graph():
    def route_after_understand(state: ChatState) -> str:
        return END  # các nhánh business_financial / business_news bổ sung sau

    graph = StateGraph(ChatState)
    graph.add_node("query_understand", query_understand)
    graph.add_edge(START, "query_understand")
    graph.add_conditional_edges("query_understand", route_after_understand)
    return graph.compile()
```

- `build_graph()` được cache bằng `lru_cache` → **không** dựng lại graph mỗi tin
  nhắn.
- `route_after_understand` hiện chỉ trả `END`. Khi thêm tool, đây là điểm rẽ nhánh
  theo `result.question_type` (vd `business_financial` / `news`).
- Ngay khi **import** module này, `get_gcp_key()` được gọi để warm cache GCP key
  cho LiteLLM/Gemini → lần gọi LLM đầu tiên không phải đọc lại secrets.

***

## 5. Client gọi LLM cho query understand

Nguồn: [call_llm_query_understand.py](../../../backend/modules/llm/integrations/call_llm_query_understand.py)

Luồng của `QueryUnderstandClient.complete(...)`:

1. Load prompt template từ MLflow Prompt Registry (nếu chưa truyền template đã
   cache).
2. Render prompt với biến `question` và `question_context`.
3. Gọi LLM qua **LiteLLM** (`completion(...)`) với `response_format=QueryUnderstandResult`.
4. Parse text trả về thành `QueryUnderstandResult` (pydantic).

Chi tiết:

- `model`: nếu `model_name` không chứa `/` thì tự thêm prefix `openai/`.
- `timeout` (mặc định 15s) chặn lời gọi treo; `num_retries` (mặc định 2) tự thử
  lại khi lỗi tạm thời (vd 503).
- `_extract_text(...)`: bỏ block `reasoning`, chỉ giữ `text` khi model reasoning
  trả `content` dạng list block.
- `base_url`: chỉ cần cho endpoint tự host (vd Databricks AI Gateway); Gemini
  (Google AI Studio) thì bỏ trống.

### 5.1 Prompt Registry

Nguồn: [prompt_register.py](../../../backend/utils/prompts/prompt_register.py)

- Tên prompt mặc định: `finance_agent_2026.finance_agent_2026_prompt.query_understand`.
- `load_prompt_template(...)` dùng `MlflowClient` (read-only) và tải theo alias
  `production` mặc định.

***

## 6. `question_context` và DomainCorpus

Nguồn: [domain_context_service.py](../../../backend/modules/llm/services/domain_context_service.py),
[query_understand.py (schema)](../../../backend/modules/llm/schemas/query_understand.py)

`question_context` là ngữ cảnh (danh mục thực thể đã biết) truyền vào prompt.
`_to_context_string(...)` chuẩn hoá 3 dạng đầu vào:

| Đầu vào | Xử lý |
| ------- | ----- |
| `None` | Dùng corpus mặc định nạp từ `data/domain_corpus.json` |
| `DomainCorpus` | Render thành chuỗi qua `DomainContextService.build(...)` |
| `str` | Giữ nguyên |

`DomainCorpus` (dataclass, frozen) gồm: `people`, `companies`, `funds`,
`commodities`, `topics`. `DomainContextService.build(...)` render thành các dòng
`nhãn: [a, b, c]`, bỏ nhóm rỗng.

Corpus mặc định: [domain_corpus.json](../../../backend/modules/llm/data/domain_corpus.json)
(đường dẫn tính từ `modules/llm/data/`, cache qua `lru_cache` trong
`load_domain_corpus`).

***

## 7. Output của query understand

Nguồn: [query_understand.py (schema)](../../../backend/modules/llm/schemas/query_understand.py)

`QueryUnderstandResult`:

| Field | Kiểu | Ý nghĩa |
| ----- | ---- | ------- |
| `question_type` | `Literal` | `news` / `economy_knowledge` / `business_financial` / `irrelevant` / `greeting` |
| `stocks_mention` | `list[str]` | Mã cổ phiếu/công ty được nhắc (viết hoa) |
| `person_mention` | `list[str]` | Tên cá nhân được nhắc |
| `vietnamese_with_diacritics` | `str` | Câu hỏi đã thêm dấu; rỗng nếu `irrelevant`/`greeting` |

`question_type` dùng `Literal` → pydantic sinh `enum` trong JSON schema gửi kèm
`response_format`, ép model chỉ trả 1 trong các giá trị hợp lệ; nếu model trả
sai, `model_validate_json(...)` raise `ValidationError` ngay.

***

## 8. Runner

Nguồn: [runner.py](../../../backend/modules/llm/chat_agent/runner.py)

`run_graph(graph, question, on_node=None, chat_historical="")` chạy graph và trả
về state cuối:

- Mở span gốc MLflow (`mlflow.start_span(name="run_floating_chat_graph", ...)`).
- Stream theo từng node (`stream_mode="updates"`) thay vì `invoke` để báo tiến
  độ.
- `on_node(node_name, state)` (nếu truyền) được gọi sau MỖI node với state tích
  luỹ, để tầng UI cập nhật dòng trạng thái.

Tách khỏi tầng Streamlit để `floating_chat` và `financial_chatbot` tái sử dụng
(chỉ nhận graph + câu hỏi, không đụng `st.session_state`).

***

## 9. API endpoint

Nguồn: [chat.py (router)](../../../backend/modules/llm/router/chat.py)

```
POST /api/llm/chat
```

- Request (`ChatInput`): `{ "question": "..." }`.
- Response (`ChatOutput`): `{ "answer": ... | null, "result": QueryUnderstandResult }`.
- Endpoint để dạng `def` (sync) vì graph/node gọi LLM blocking; FastAPI tự chạy
  trong threadpool nên không chặn event loop.

Router được mount trong [main.py](../../../backend/main.py).

***

## 10. Ví dụ request

```bash
curl -X POST http://localhost:8000/api/llm/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "ACB quý 3 lãi bao nhiêu?"}'
```

Kết quả trả về dạng:

```json
{
  "answer": null,
  "result": {
    "question_type": "business_financial",
    "stocks_mention": ["ACB"],
    "person_mention": [],
    "vietnamese_with_diacritics": "ACB quý 3 lãi bao nhiêu?"
  }
}
```

Câu ngoài phạm vi / chào hỏi sẽ có `answer` là chuỗi trả lời ngay (không gọi
tool).

***

## 11. Mở rộng tiếp (định hướng)

- Thêm node `business_financial` / `business_news` và gắn tool tra cứu dữ liệu.
- Đổi `route_after_understand` để rẽ nhánh theo `result.question_type`.
- Thêm node `generate_answer` render câu trả lời cuối (tiêu thụ cả
  `chat_historical`, `question_context` và kết quả tool).
- Khi hoàn thiện, thay `ChatOutput` (đang dùng thẳng kết quả `query_understand`)
  bằng output cuối ổn định hơn.
