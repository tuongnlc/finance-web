# Chatbot Flow — Conversation, Session & lưu Message vào DB

Tài liệu mô tả **luồng dữ liệu** của trang Chatbot (`/chatbot`) sau khi nối API:
khi user gửi tin đầu tiên, frontend **tạo conversation → tạo session → ghi message
của user xuống DB**. Reply của bot hiện vẫn là mock, **không** lưu DB.

Trạng thái: **đã nối API tạo conversation / session / message**. Bot reply vẫn mock.

> Cập nhật lần cuối: 2026-12-31

***

## 1. Tổng quan

Một phiên chat gồm 3 thực thể, mỗi lần gửi tin đầu tiên sẽ tạo mới dần:

```
conversation (ai_chatbot.conversation)     ← tạo trước, là "gốc" của phiên
   └─ session (ai_chatbot.chat_session)    ← gắn vào conversation_id
         └─ messages (ai_chatbot.messages) ← gắn vào conversation_id
```

- `conversation` và `session` chỉ tạo **một lần** cho cả phiên chat (lazy — tạo ở tin đầu).
- `message` được ghi **mỗi lần** user gửi tin (chỉ message của user).
- `id` của cả 3 đều do **client sinh** (`crypto.randomUUID()`); server chỉ sinh timestamp.

***

## 2. File liên quan

| File | Vai trò |
|---|---|
| [ChatbotPage.tsx](../../../frontend/src/pages/ChatbotPage.tsx) | Giữ state `conversationId`, `sessionId`, `messages`; điều phối luồng gửi |
| [api/chatbot.ts](../../../frontend/src/api/chatbot.ts) | `createConversation`, `createSession`, `createMessage` — gọi backend |
| [ui_messages.ts](../../../frontend/src/types/chatbot/ui_messages.ts) | Kiểu `ChatMessage` cho UI (`role: user \| bot`) |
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

***

## 3. Luồng một lần gửi tin

Toàn bộ nằm trong `handleSend()` ở [ChatbotPage.tsx](../../../frontend/src/pages/ChatbotPage.tsx).

```
User bấm Gửi / Enter
   │
   ▼
handleSend()
   │
   ├─(1) Optimistic: append NGAY 2 tin vào UI (user + bot mock), clear input
   │        → UI phản hồi tức thì, KHÔNG chờ API
   │
   ├─(2) Nếu sessionId == null (tin đầu của phiên):
   │        POST /api/chatbot/conversations  { id }
   │          → lưu conversationId state + biến cục bộ
   │        POST /api/chatbot/sessions       { id, conversation_id }
   │          → lưu sessionId state
   │        (fail bước này → báo lỗi "Không tạo được phiên chat", dừng, không ghi message)
   │
   └─(3) POST /api/chatbot/messages          { id, conversation_id, content }
            → CHỈ message của user; reply bot mock bị BỎ QUA
            (fail bước này → message vẫn hiển thị, chỉ báo lỗi "Không lưu được tin nhắn")
```

Điểm mấu chốt:

- **Optimistic UI**: tin nhắn hiện ngay trước khi API trả về; nếu bước (2)/(3) fail thì **không rollback**.
- **Lazy init**: conversation + session chỉ tạo ở tin đầu; các tin sau dùng lại `conversationId` đã lưu.
- **Chỉ lưu 1 chiều**: chỉ tin của user ghi DB; tin bot (`getDefaultReply`) chỉ nằm trên UI.

***

## 4. Chi tiết từng bước

### (1) Hiện tin nhắn ngay (optimistic)

```ts
setMessages((prev) => [
  ...prev,
  { id: crypto.randomUUID(), role: 'user', content: text },
  { id: crypto.randomUUID(), role: 'bot', content: getDefaultReply(text) },
])
setInput('')
```

- Sinh 2 tin với `id = crypto.randomUUID()` (UUID hợp lệ để làm `key`).
- Tin `role='bot'` là **mock**, không gửi xuống backend.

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

### (3) Ghi message của user xuống DB (mỗi lần gửi)

```ts
await createMessage({
  id: crypto.randomUUID(),
  conversation_id: currentConversationId,
  content: text,
})
```

- `POST /api/chatbot/messages` với body `{ id, conversation_id, content }`.
- Các field còn lại của bảng (`space_id`, `user_id`, `message_url`, `status`) để trống (`null`).
- Backend sinh `created_timestamp` + `created_at` rồi commit.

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

Prefix chung `/api/chatbot` (khai báo ở `APIRouter`).

| Method | Path | Body | Mã | Dùng khi |
|---|---|---|---|---|
| POST | `/conversations` | `{ id }` | 201 | Tin đầu — tạo cuộc trò chuyện |
| POST | `/sessions` | `{ id, conversation_id }` | 201 | Tin đầu — tạo phiên chat |
| POST | `/messages` | `{ id, conversation_id, content }` | 201 | Mỗi lần gửi — ghi tin user |

Base URL ở frontend là **đường dẫn tương đối** `'/api/chatbot'` (xem [api/chatbot.ts](../../../frontend/src/api/chatbot.ts)),
không hardcode `localhost:8000`:

- **Dev**: Vite proxy `/api` → `http://localhost:8000`.
- **Databricks Apps**: frontend và backend cùng origin (backend mount `static`) nên đường dẫn tương đối tự trỏ đúng.

***

## 7. Xử lý lỗi

Hai nhánh lỗi được tách riêng trong `handleSend()`:

| Giai đoạn | Thông báo | Message trên UI |
|---|---|---|
| Tạo conversation / session fail | `"Không tạo được phiên chat, vui lòng thử lại."` | Vẫn hiển thị (đã append optimistic), **không** ghi DB |
| Ghi message fail | `"Không lưu được tin nhắn, vui lòng thử lại."` | Vẫn hiển thị, không rollback |

- Khi tạo conversation/session fail, lần gửi sau (`sessionId` vẫn `null`) sẽ **thử tạo lại**.
- Không có `conversation_id` thì không thể ghi message → dừng giữa luồng (guard `currentConversationId === null`).

***

## 8. Ghi chú / điểm cần lưu ý

- **Bảng `messages` không có cột `role`** → DB không phân biệt user/bot; UI tự quyết định qua
  `role` trong `ChatMessage`. Hiện chỉ lưu tin của user nên chưa cần `role`.
- **`content` là varchar(255)**: tin nhắn dài hơn 255 ký tự sẽ lỗi khi ghi DB. Cần đổi sang `text`
  nếu muốn nội dung dài.
- **`conversation.session_id` hiện đang `null`**: frontend tạo session riêng nhưng không cập nhật
  ngược `session_id` vào conversation. Nếu cần truy vết 2 chiều thì phải bổ sung.
- **Reply bot vẫn mock** ([getDefaultReply](../../../frontend/src/pages/ChatbotPage.tsx)): khi nối LLM thật
  thì cần thêm nguồn sinh reply (không thuộc phạm vi tài liệu này).
- **Tên file type dễ nhầm**: `ui_messages.ts` (UI) vs `message.ts` (DTO backend).
- Xem thêm: [chatbot_ui.MD](./chatbot_ui.MD) — cấu trúc UI khung chat.
