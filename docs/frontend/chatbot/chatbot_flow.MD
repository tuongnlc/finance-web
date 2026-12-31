# Chatbot Flow — Conversation, Session, Message vào DB & gọi LLM

Tài liệu mô tả **luồng dữ liệu** của trang Chatbot (`/chatbot`) sau khi nối API:
khi user gửi tin đầu tiên, frontend **tạo conversation → tạo session → ghi message
của user xuống DB**, đồng thời **gọi LLM (`/api/llm/chat`) và hiện kết quả ra UI**.
Kết quả LLM hiện **chưa** được lưu xuống DB.

Trạng thái: **đã nối API tạo conversation / session / message** và **đã nối LLM chat**.

> Cập nhật lần cuối: 2026-12-31

***

## 1. Tổng quan

Một phiên chat gồm 3 thực thể lưu DB, tạo mới dần ở tin đầu tiên:

```
conversation (ai_chatbot.conversation)     ← tạo trước, là "gốc" của phiên
   └─ session (ai_chatbot.chat_session)    ← gắn vào conversation_id
         └─ messages (ai_chatbot.messages) ← gắn vào conversation_id
```

- `conversation` và `session` chỉ tạo **một lần** cho cả phiên chat (lazy — tạo ở tin đầu).
- `message` được ghi **mỗi lần** user gửi tin (chỉ message của user).
- `id` của cả 3 đều do **client sinh** (`crypto.randomUUID()`); server chỉ sinh timestamp.

Song song với việc lưu DB, mỗi lần gửi còn gọi **LLM** để lấy câu trả lời hiển thị lên UI
(không lưu DB).

***

## 2. File liên quan

| File | Vai trò |
|---|---|
| [ChatbotPage.tsx](../../../frontend/src/pages/ChatbotPage.tsx) | Giữ state `conversationId`, `sessionId`, `messages`; điều phối luồng gửi |
| [api/chatbot.ts](../../../frontend/src/api/chatbot.ts) | `createConversation`, `createSession`, `createMessage` — gọi backend |
| [api/llm.ts](../../../frontend/src/api/llm.ts) | `sendChat` — gọi endpoint LLM `/api/llm/chat` |
| [ui_messages.ts](../../../frontend/src/types/chatbot/ui_messages.ts) | Kiểu `ChatMessage` cho UI (`role: user \| bot`) |
| [llm_response.ts](../../../frontend/src/types/chatbot/llm_response.ts) | Kiểu `ChatOutput`, `QueryUnderstandResult` — response của LLM |
| [message.ts](../../../frontend/src/types/chatbot/message.ts) | Kiểu `Message` — khớp DTO `MessageResponse` của backend |
| [conversation.ts](../../../frontend/src/types/chatbot/conversation.ts) | Kiểu `Conversation` — khớp `ConversationResponse` |
| [session.ts](../../../frontend/src/types/chatbot/session.ts) | Kiểu `ChatSession` — khớp `ChatSessionResponse` |

Backend (module `ai_chatbot`) theo kiến trúc 3 tầng
(xem [crud_overview.MD](../../backend/crud/crud_overview.MD)):

| Tầng | File |
|---|---|
| Router (HTTP) | [router/conversation.py](../../../backend/modules/ai_chatbot/router/conversation.py), [router/session.py](../../../backend/modules/ai_chatbot/router/session.py), [router/message.py](../../../backend/modules/ai_chatbot/router/message.py) |
| Service (nghiệp vụ) | [service/conversation.py](../../../backend/modules/ai_chatbot/service/conversation.py), [service/session.py](../../../backend/modules/ai_chatbot/service/session.py), [service/message.py](../../../backend/modules/ai_chatbot/service/message.py) |
| Repository (DB) | [repository/](../../../backend/modules/ai_chatbot/repository/) |
| DI | [dependencies.py](../../../backend/modules/ai_chatbot/dependencies.py) |

Endpoint LLM nằm ở module `llm`: [router/chat.py](../../../backend/modules/llm/router/chat.py)
(schema [schemas/chat/chat.py](../../../backend/modules/llm/schemas/chat/chat.py)).

***

## 3. Luồng một lần gửi tin

Toàn bộ nằm trong `handleSend()` ở [ChatbotPage.tsx](../../../frontend/src/pages/ChatbotPage.tsx).

```
User bấm Gửi / Enter
   │
   ▼
handleSend()
   │
   ├─(1) Optimistic: append NGAY tin của user vào UI, clear input
   │        → UI phản hồi tức thì, KHÔNG chờ API
   │
   ├─(2) Nếu sessionId == null (tin đầu của phiên):
   │        POST /api/chatbot/conversations  { id }
   │          → lưu conversationId state + biến cục bộ
   │        POST /api/chatbot/sessions       { id, conversation_id }
   │          → lưu sessionId state
   │        (fail bước này → báo lỗi "Không tạo được phiên chat", dừng)
   │
   ├─(3) Bắn POST /api/chatbot/messages  { id, conversation_id, content }
   │        → CHỈ message của user; KHÔNG await, chạy nền song song với (4)
   │        (fail → message vẫn hiển thị, chỉ báo lỗi "Không lưu được tin nhắn")
   │
   └─(4) await POST /api/llm/chat  { question }
            → nhận ChatOutput, append tin bot với content = str(JSON) của reply
            (fail → báo lỗi "Không gọi được LLM")
```

Điểm mấu chốt:

- **Optimistic UI**: tin của user hiện ngay trước khi API trả về; nếu bước (2) fail thì **không rollback**.
- **Lazy init**: conversation + session chỉ tạo ở tin đầu; các tin sau dùng lại `conversationId` đã lưu.
- **Lưu & hỏi LLM song song**: ghi message DB (bước 3) không `await`, chạy cùng lúc với gọi LLM
  (bước 4) → tổng thời gian ≈ bước chậm nhất, không cộng dồn.
- **Kết quả LLM chưa lưu DB**: tin bot chỉ nằm trên UI.

***

## 4. Chi tiết từng bước

### (1) Hiện tin của user ngay (optimistic)

```ts
setMessages((prev) => [
  ...prev,
  { id: crypto.randomUUID(), role: 'user', content: text },
])
setInput('')
```

- Chỉ append tin của user; tin `role='bot'` do LLM sinh ở bước (4).
- Sinh `id = crypto.randomUUID()` (UUID hợp lệ để làm `key`).

### (2) Tạo conversation rồi session (chỉ tin đầu)

Cờ nhận biết tin đầu là `sessionId === null`. Khi đó:

| Bước | Request | Body | Trả về |
|---|---|---|---|
| 2a | `POST /api/chatbot/conversations` | `{ id }` | `ConversationResponse` (201) |
| 2b | `POST /api/chatbot/sessions` | `{ id, conversation_id }` | `ChatSessionResponse` (201) |

- `conversation_id` của session chính là `conversation.id` vừa tạo ở 2a.
- Backend sinh `created_timestamp` (epoch **milli-giây**) và `created_at` (date) trong service,
  không nhận từ client.
- Sau khi xong: lưu `setConversationId(conversation.id)` và `setSessionId(session.id)`.

### (3) Ghi message của user xuống DB (mỗi lần gửi, KHÔNG await)

```ts
const savedMessage =
  currentConversationId === null
    ? Promise.resolve()
    : createMessage({
        id: crypto.randomUUID(),
        conversation_id: currentConversationId,
        content: text,
      })
savedMessage.catch(() =>
  setError('Không lưu được tin nhắn, vui lòng thử lại.'),
)
```

- `POST /api/chatbot/messages` với body `{ id, conversation_id, content }`.
- Các field còn lại của bảng (`space_id`, `user_id`, `message_url`, `status`) để trống (`null`).
- Backend sinh `created_timestamp` + `created_at` rồi commit.
- **Không `await`**: request lưu bắn đi rồi chạy tiếp ngay xuống bước (4). Vì không await nên
  phải `.catch()` để bắt lỗi (chỉ báo, không chặn câu trả lời của LLM).

### (4) Gọi LLM lấy câu trả lời (mỗi lần gửi)

```ts
const reply = await sendChat({ question: text })
setMessages((prev) => [
  ...prev,
  {
    id: crypto.randomUUID(),
    role: 'bot',
    content: JSON.stringify(reply, null, 2),
  },
])
```

- `POST /api/llm/chat` với body `{ question }`; trả về `ChatOutput` (`{ answer, result }`).
- Nội dung tin bot hiện là **str(JSON)** của `reply` để xem kết quả; `answer` có thể `null` nên
  chưa dùng làm nội dung chính.
- Trong lúc chờ, UI hiện dòng "Đang trả lời..." (dựa vào state `sending`).

***

## 5. Bảng dữ liệu (schema `ai_chatbot`)

### `conversation`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | uuid | **PK**, client sinh (default `gen_random_uuid()`) |
| `space_id` | varchar(255) | null |
| `user_id` | varchar(255) | null |
| `created_timestamp` | bigint | server sinh (epoch ms) |
| `status` | varchar(50) | null |
| `created_at` | date | server sinh |
| `session_id` | uuid | null — **hiện frontend không set** |
| `title` | varchar(255) | null |

### `chat_session`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | uuid | **PK**, client sinh |
| `created_timestamp` | bigint | server sinh (epoch ms) |
| `conversation_id` | uuid | trỏ tới `conversation.id` |

### `messages`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | uuid | **PK**, client sinh |
| `conversation_id` | uuid | trỏ tới `conversation.id` |
| `space_id` | varchar(255) | null |
| `user_id` | varchar(255) | null |
| `created_timestamp` | bigint | server sinh (epoch ms) |
| `message_url` | varchar(255) | null |
| `status` | varchar(255) | null |
| `content` | varchar(255) | nội dung tin của user — **giới hạn 255 ký tự** |
| `created_at` | date | server sinh |

***

## 6. API endpoints đang dùng

### Module chatbot — prefix `/api/chatbot`

| Method | Path | Body | Mã | Dùng khi |
|---|---|---|---|---|
| POST | `/conversations` | `{ id }` | 201 | Tin đầu — tạo cuộc trò chuyện |
| POST | `/sessions` | `{ id, conversation_id }` | 201 | Tin đầu — tạo phiên chat |
| POST | `/messages` | `{ id, conversation_id, content }` | 201 | Mỗi lần gửi — ghi tin user |

### Module LLM — prefix `/api/llm`

| Method | Path | Body | Trả về | Dùng khi |
|---|---|---|---|---|
| POST | `/chat` | `{ question }` | `ChatOutput` = `{ answer: string \| null, result: QueryUnderstandResult }` | Mỗi lần gửi — lấy câu trả lời hiển thị UI |

`QueryUnderstandResult` = `{ question_type, stocks_mention, person_mention, vietnamese_with_diacritics }`.

Base URL ở frontend là **đường dẫn tương đối** (`'/api/chatbot'`, `'/api/llm'`),
không hardcode `localhost:8000`:

- **Dev**: Vite proxy `/api` → `http://localhost:8000`.
- **Databricks Apps**: frontend và backend cùng origin (backend mount `static`) nên đường dẫn tương đối tự trỏ đúng.

***

## 7. Xử lý lỗi

Các nhánh lỗi được tách riêng trong `handleSend()`:

| Giai đoạn | Thông báo | Trạng thái UI |
|---|---|---|
| Tạo conversation / session fail | `"Không tạo được phiên chat, vui lòng thử lại."` | Tin user vẫn hiển thị (đã append optimistic), dừng, **không** gọi LLM |
| Ghi message fail | `"Không lưu được tin nhắn, vui lòng thử lại."` | Tin user vẫn hiển thị, câu trả lời LLM vẫn hiện bình thường |
| Gọi LLM fail | `"Không gọi được LLM, vui lòng thử lại."` | Không có tin bot |

- Khi tạo conversation/session fail, lần gửi sau (`sessionId` vẫn `null`) sẽ **thử tạo lại**.
- Không có `conversation_id` thì không thể ghi message → vẫn tiếp tục gọi LLM (guard chỉ bỏ qua bước ghi message).

***

## 8. Ghi chú / điểm cần lưu ý

- **Tin bot chưa lưu DB**: kết quả LLM chỉ ở UI; `ChatOutput`/`QueryUnderstandResult` chưa được ghi
  xuống bảng nào (chưa có bảng `llm_response` hoặc tương đương).
- **Bảng `messages` không có cột `role`** → DB không phân biệt user/bot; UI tự quyết định qua
  `role` trong `ChatMessage`. Hiện chỉ lưu tin của user nên chưa cần `role`.
- **`content` là varchar(255)**: tin nhắn dài hơn 255 ký tự sẽ lỗi khi ghi DB. Cần đổi sang `text`
  nếu muốn nội dung dài.
- **Nội dung tin bot là str(JSON)**: đang `JSON.stringify(reply, null, 2)` để xem toàn bộ kết quả;
  khi có câu trả lời hoàn chỉnh thì nên đổi sang hiển thị `answer` (kèm fallback khi `null`).
- **`conversation.session_id` hiện đang `null`**: frontend tạo session riêng nhưng không cập nhật
  ngược `session_id` vào conversation. Nếu cần truy vết 2 chiều thì phải bổ sung.
- **Tên file type dễ nhầm**: `ui_messages.ts` (UI) vs `message.ts` (DTO backend).
- Xem thêm: [chatbot_ui.MD](./chatbot_ui.MD) — cấu trúc UI khung chat.
