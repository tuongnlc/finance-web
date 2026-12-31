# Stream response: từ backend sang frontend

Tài liệu mô tả cách chat agent (graph LangGraph nhiều bước) **stream tiến trình
từng bước** từ backend ra frontend theo thời gian thực: mỗi bước chạy xong sẽ
đẩy một dòng trạng thái về UI, kết thúc bằng câu trả lời cuối.

> Cập nhật lần cuối: 2026-12-31
>
> Liên quan: [graph_v2.MD](./backend/llm/graph_v2.MD) (cấu trúc graph, node,
> runner), [chatbot_flow.MD](./frontend/chatbot/chatbot_flow.MD) (luồng UI chatbot).

***

## 1. Vì sao cần stream

Graph xử lý một câu hỏi gồm nhiều bước (node) chạy tuần tự:

```
query_understand → (router) → business_financial_tool / business_news_tool → generate_answer
```

Nếu chỉ trả về một response trọn gói thì trong suốt thời gian đó UI chỉ hiển thị
một dòng "Đang trả lời..." chung chung. Stream cho phép UI đổi text theo đúng
bước agent đang chạy (phân tích → tra cứu → tổng hợp).

Cơ chế: endpoint trả về **NDJSON** (mỗi dòng là một JSON event). Backend dùng
`graph.stream(..., stream_mode="updates")` để phát event sau mỗi node; frontend
dùng `fetch` + `ReadableStream` để đọc dần và cập nhật UI.

***

## 2. Kiến trúc luồng

```
Frontend (fetch POST)                Backend (FastAPI)
─────────────────────                ─────────────────
sendChat({question,onEvent})
   │  POST /api/llm/chat  ──────────►  chat(payload: ChatInput)
   │                                     │  StreamingResponse(_event_stream(...))
   │                                     ▼
   │                                  stream_graph(graph, question)   (generator)
   │                                     │  for chunk in graph.stream(updates):
   │                                     │      yield (node_name, state)
   │  ◄── {"type":"status",...}\n ───────┤  map node → message
   │  ◄── {"type":"status",...}\n ───────┤
   │  ◄── {"type":"final","answer":...}\n┘
   │
   ├─ status event → setStatus(message)     (ghi đè dòng trạng thái)
   ├─ final  event → append tin nhắn bot
   └─ finally      → setStatus(null)        (ẩn dòng trạng thái)
```

***

## 3. Contract (NDJSON event)

Mỗi event là một dòng JSON, phân biệt bằng field `type`:

| `type` | Payload | Ý nghĩa |
| ------ | ------- | ------- |
| `status` | `{ "type": "status", "step": <node>, "message": <text> }` | Một bước vừa chạy xong |
| `final` | `{ "type": "final", "answer": <str> }` | Câu trả lời cuối cùng của agent |
| `error` | `{ "type": "error", "message": <text> }` | Lỗi xảy ra giữa chừng |

Ví dụ nội dung stream (một câu hỏi `business_financial`):

```
{"type":"status","step":"query_understand","message":"Đang phân tích câu hỏi..."}
{"type":"status","step":"business_financial_tool","message":"Đang tra cứu dữ liệu..."}
{"type":"status","step":"generate_answer","message":"Đang tổng hợp câu trả lời..."}
{"type":"final","answer":"- PTSC M&C ...\n- ..."}
```

Lưu ý:

- Backend dùng `ensure_ascii=False` nên tiếng Việt (và `\n` trong `answer`) được
  giữ nguyên.
- Event `final` luôn là event cuối cùng khi thành công; nếu lỗi thì thay bằng
  event `error` (không có `final`).
- Vì là **NDJSON** (không phải SSE), `Content-Type` là
  `application/x-ndjson`, mỗi event kết thúc bằng `\n`.

***

## 4. Backend

### 4.1 Runner — nguồn phát tiến trình

Nguồn: [runner.py](../backend/modules/llm/chat_agent/runner.py)

`stream_graph(...)` là generator chạy graph và yield `(node_name, state)` **sau
mỗi node**, nhờ `stream_mode="updates"`:

```python
def stream_graph(graph, question, chat_historical=""):
    with mlflow.start_span(name=TRACE_SPAN_NAME, span_type="CHAIN") as span:
        span.set_inputs({"question": question})
        state: dict[str, Any] = {}
        for chunk in graph.stream(
            {"question": question, "chat_historical": chat_historical},
            stream_mode="updates",
        ):
            for node_name, node_output in chunk.items():
                state.update(node_output)
                yield node_name, state
        span.set_outputs(state)
```

`run_graph(...)` giữ nguyên chữ ký cũ, giờ chỉ là lớp mỏng gọi `stream_graph` và
gọi `on_node(node_name, state)` sau mỗi node (tương thích caller cũ như Streamlit).

### 4.2 Endpoint — đóng gói thành NDJSON

Nguồn: [chat.py (router)](../backend/modules/llm/router/chat.py)

```
POST /api/llm/chat
```

- Request ([ChatInput](../backend/modules/llm/schemas/chat/chat.py)): `{ "question": "..." }`.
- Response: `StreamingResponse` với `media_type="application/x-ndjson"`.

Map node → text trạng thái:

| Node | `message` |
| ---- | --------- |
| `query_understand` | `Đang phân tích câu hỏi...` |
| `business_financial_tool` | `Đang tra cứu dữ liệu...` |
| `business_news_tool` | `Đang tra cứu dữ liệu...` |
| `generate_answer` | `Đang tổng hợp câu trả lời...` |

```python
def _event_stream(question: str) -> Iterator[str]:
    try:
        graph = build_graph()
        state: dict = {}
        for node_name, current_state in stream_graph(graph, question):
            state = current_state
            message = NODE_STATUS_MESSAGES.get(node_name)
            if message is not None:
                yield _to_ndjson({"type": "status", "step": node_name, "message": message})
        yield _to_ndjson({"type": "final", "answer": state.get("answer") or ""})
    except Exception:
        logger.exception("Chat stream thất bại cho câu hỏi: %r", question)
        yield _to_ndjson({"type": "error", "message": "Không gọi được LLM, vui lòng thử lại."})
```

Điểm cần lưu ý:

- **`router` không phát event**: `route_after_understand` là conditional edge của
  LangGraph, không phải node, nên `stream_mode="updates"` không yield cho nó.
  Muốn có trạng thái riêng cho bước định tuyến thì phải tách nó thành một node
  riêng (return `{}`).
- Nhánh trả lời ngay (`irrelevant` / `greeting`) chỉ chạy `query_understand` rồi
  kết thúc → chỉ có **một** event `status` trước `final`.
- Endpoint để dạng `def` (sync) vì graph/node gọi LLM blocking; FastAPI chạy
  generator trong threadpool nên không chặn event loop.
- `ChatOutput` (response cũ dạng `{ answer }`) đã được bỏ vì không còn dùng.

### 4.3 Không bị buffer

- Không có gzip/compression middleware trong app.
- [SecurityMiddleware](../backend/security.py) chỉ **thêm header** vào
  `http.response.start`, không đọc/gom body → không phá streaming.
- [main.py](../backend/main.py) mount router qua `app.include_router(llm_chat_router)`.

***

## 5. Frontend

### 5.1 Kiểu dữ liệu event

Nguồn: [llm_response.ts](../frontend/src/types/chatbot/llm_response.ts)

```ts
export type ChatStatusEvent = { type: 'status'; step: string; message: string }
export type ChatFinalEvent  = { type: 'final';  answer: string }
export type ChatErrorEvent  = { type: 'error';  message: string }

export type ChatEvent = ChatStatusEvent | ChatFinalEvent | ChatErrorEvent
```

### 5.2 Đọc stream

Nguồn: [llm.ts](../frontend/src/api/llm.ts)

`sendChat({ question, onEvent })` gọi `fetch`, rồi đọc thân response bằng
`res.body.getReader()`. Vì một event có thể bị cắt ngang giữa hai chunk, phải
giữ lại phần dư trong `buffer` và chỉ phát những dòng đã hoàn chỉnh:

```ts
const reader = res.body.getReader()
const decoder = new TextDecoder()
let buffer = ''
for (;;) {
  const { value, done } = await reader.read()
  if (done) break
  buffer += decoder.decode(value, { stream: true })
  const lines = buffer.split('\n')
  buffer = lines.pop() ?? ''          // giữ phần dư cho chunk sau
  for (const line of lines) emitLine(line, onEvent)
}
emitLine(buffer, onEvent)             // dòng cuối nếu không có \n kết thúc
```

`emitLine` trim, bỏ dòng rỗng, `JSON.parse` rồi `onEvent(event)`.

> Không dùng `EventSource` được vì nó chỉ hỗ trợ GET, không gửi được body
> (`question`) qua POST.

### 5.3 Cập nhật UI

Nguồn: [ChatbotPage.tsx](../frontend/src/pages/ChatbotPage.tsx)

- State `status: string | null` thay cho cờ `sending`. `null` = rảnh; khác `null`
  = đang chạy (đồng thời khoá nút "Gửi" và chặn gửi trùng).
- Trước khi gọi API: `setStatus('Đang trả lời...')`.
- `onEvent`:
  - `status` → `setStatus(event.message)` (ghi đè text).
  - `final` → lưu `answer`, sau khi stream xong thì append tin nhắn bot.
  - `error` → `setError(event.message)`.
- `finally` → `setStatus(null)` để ẩn dòng trạng thái.

```tsx
await sendChat({
  question: text,
  onEvent: (event) => {
    if (event.type === 'status') setStatus(event.message)
    else if (event.type === 'final') answer = event.answer
    else setError(event.message)
  },
})
```

Câu trả lời cuối chứa `\n` thật (sau khi parse), và bubble bot đã có class
`whitespace-pre-wrap` ([MessageBubble.tsx](../frontend/src/components/chatbot/MessageBubble.tsx))
nên các gạch đầu dòng tự xuống dòng.

***

## 6. Ví dụ request

```bash
curl -N -X POST http://localhost:8000/api/llm/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "PVS có tin gì mới?"}'
```

`-N` để tắt buffer của curl, thấy event nhả dần ra:

```
{"type":"status","step":"query_understand","message":"Đang phân tích câu hỏi..."}
{"type":"status","step":"business_news_tool","message":"Đang tra cứu dữ liệu..."}
{"type":"status","step":"generate_answer","message":"Đang tổng hợp câu trả lời..."}
{"type":"final","answer":"- PTSC M&C ...\n- ..."}
```

***

## 7. Kiểm thử & lưu ý vận hành

- Chạy thử qua **Vite dev proxy** ([vite.config.ts](../frontend/vite.config.ts)
  forward `/api` → `http://localhost:8000`) và qua **Databricks Apps proxy** để
  chắc response không bị gom (buffer) thành một cục.
- Nếu tương lai thêm middleware nén (gzip) thì phải loại trừ route này, kèm
  header `X-Accel-Buffering: no` cho nginx, nếu không sẽ mất tính realtime.
- Khi client ngắt kết nối giữa chừng, `GeneratorExit` (không thuộc `Exception`)
  sẽ dừng generator; event `error` không bị phát oan.
- Lỗi giữa các node được bắt trong `_event_stream` → frontend hiển thị qua state
  `error` thay vì treo "Đang trả lời...".

***

## 8. Mở rộng tiếp (định hướng)

- Tách bước định tuyến thành node riêng nếu muốn hiển thị trạng thái "đang định
  tuyến".
- Stream câu trả lời cuối theo **từng token** (chế độ `messages` của LangGraph)
  để chữ hiện dần như ChatGPT.
- Đính kèm metadata trung gian (vd tài liệu tool lấy về) vào event `status` của
  bước `call_tool`.
