# Chatbot UI — Cấu trúc & cơ chế hiện tại

Tài liệu này mô tả phần **UI khung chat** của trang Chatbot (`/chatbot`): gồm những component nào, luồng gửi/nhận tin ra sao, và các điểm bố cục (canh giữa) cần lưu ý.

Trạng thái: **UI + trả lời mặc định (mock)**. Chưa nối API thật, chưa tách hết component.

## 1. Mục tiêu giai đoạn này

- Dựng **khung UI** chat (ô nhập + vùng hiển thị tin).
- Khi user nhập tin → hiển thị tin của user + **một câu trả lời mặc định** (mock) của bot.
- Chưa cần: gọi API thật, nút like/copy, mic, tab.

## 2. Các file liên quan

| File | Vai trò |
|---|---|
| `frontend/src/pages/ChatbotPage.tsx` | Trang `/chatbot`; giữ state `messages`, `input`; xử lý gửi tin; dựng bố cục |
| `frontend/src/components/chatbot/MessageList.tsx` | Danh sách tin; render `MessageBubble`; trạng thái rỗng; auto-scroll |
| `frontend/src/components/chatbot/MessageBubble.tsx` | Hiển thị **một** tin (user hoặc bot) |
| `frontend/src/types/chatbot/messages.ts` | Kiểu `Message` — khớp DTO `Message` của backend |
| `frontend/src/App.tsx` | Đã có sẵn route `/chatbot` → `ChatbotPage` |

> `frontend/src/types/chatbot/llm_response.ts` đã được tạo nhưng **còn rỗng** (chưa dùng).

## 3. Cây component & luồng

```
ChatbotPage (giữ state: messages, input, isEmpty)
└─ khung chat (flex-col)
   ├─ MessageList messages={messages}
   │  ├─ (rỗng)  → khối chào "Chúng ta nên bắt đầu từ đâu nhỉ?"
   │  └─ (có tin) → MessageBubble × n  (+ điểm neo auto-scroll)
   └─ thanh nhập: <input> + nút "Gửi"
```

Luồng khi user bấm Gửi (hoặc Enter):

```
gõ tin → handleSend()
  → thêm 1 tin role=user
  → thêm 1 tin role=bot với nội dung getDefaultReply(text)
  → xoá ô nhập  → MessageList render lại
```

## 4. Chi tiết từng phần

### a) `ChatbotPage.tsx` — nơi giữ state

- `messages: ChatMessage[]`: danh sách tin để render (nguồn sự thật duy nhất).
- `input: string`: nội dung đang gõ.
- `isEmpty`: `messages.length === 0` — dùng để đổi bố cục (xem mục 6).
- `handleSend()`:
  - `trim()` và bỏ qua nếu rỗng;
  - thêm **2 tin** cùng lúc (user + bot), mỗi tin có `id` sinh bằng `crypto.randomUUID()` (giống UUID backend dùng làm `key`);
  - xoá `input`.
- `handleKeyDown()`: **Enter** gửi, **Shift+Enter** xuống dòng.
- Nút "Gửi" `disabled` khi ô nhập rỗng.

### b) `MessageList.tsx` — danh sách + trạng thái rỗng

- Nhận `messages`, `.map` ra `MessageBubble` với `key={message.id}`.
- **Trạng thái rỗng**: trả về khối chào căn giữa (`mb-6 text-center`, chữ `text-3xl text-slate-200`).
- **Có tin**: `<div className="flex flex-1 flex-col gap-4 overflow-y-auto p-4">` chứa các bong bóng.
- **Auto-scroll**: `useRef` gắn vào một `<div>` neo ở cuối danh sách + `useEffect` theo `messages.length` → `scrollIntoView()` để luôn cuộn xuống tin mới nhất.

### c) `MessageBubble.tsx` — một tin nhắn

Props: `{ role: 'user' | 'bot', content: string }`.

- **user** → căn phải, bong bóng **có nền** (`rounded-2xl bg-slate-200 dark:bg-slate-800`).
- **bot** → căn trái, **chỉ chữ** (không nền, không bo góc).
- Cả hai dùng `max-w-[75%]`, `whitespace-pre-wrap`, `break-words`.
- Việc căn lề do `div` bao ngoài quyết định (`justify-end` / `justify-start`).

### d) `types/chatbot/messages.ts` — kiểu dữ liệu

`Message` mô tả đúng DTO `Message` của backend (UUID → `string`, `Optional[...] = None` → `... | null`, `date` → `string`):

```ts
export type Message = {
  id: string
  space_id: string | null
  conversation_id: string | null
  user_id: string | null
  created_timestamp: number | null
  message_url: string | null
  status: string | null
  content: string | null
  created_at: string | null
}
```

> Lưu ý: DTO backend **không có field `role`** → UI hiện tự quyết định user/bot qua `role`, không suy ra từ `Message`.

## 5. Trả lời mặc định (mock)

Trong `ChatbotPage.tsx`:

```ts
function getDefaultReply(userText: string): string {
  return `Mình đã nhận: "${userText}". (Bot demo chưa nối API)`
}
```

Khi nối API thật: thay lời gọi `getDefaultReply(text)` bằng kết quả từ `api/chatbot.ts` (map DTO → tin hiển thị).

## 6. Bố cục & các điểm canh giữa

- **Chiều cao trang**: `<section>` dùng `h-[calc(100svh_-_3.5rem)]` — viewport trừ navbar (`Navbar` cao `h-14` = `3.5rem`).
  - Vì `#root` dùng `min-height` (không phải `height`), chuỗi `h-full` bị đứt → nội dung dồn lên đỉnh. Dùng `calc` để có chiều cao xác định.
  - **Đổi chiều cao navbar thì phải sửa lại số `3.5rem`.**
- **Khung chat**: `mx-auto w-full max-w-3xl` → cột rộng tối đa 3xl, **căn giữa ngang**.
- **Trạng thái rỗng**: khung chat thêm `justify-center` để nhóm **[câu chào + ô nhập]** đứng giữa màn hình, ô nhập nằm **ngay dưới** câu chào.
- **Khi có tin**: khối rỗng không còn `justify-center`/`flex-1` → danh sách giãn đầy, **ô nhập nằm dưới cùng**.
- **Ô nhập**: `rounded-full`, `px-5 py-4` (dạng pill, cao); khối chứa `mx-auto max-w-2xl` nên hẹp hơn khung chat. Nút "Gửi" cùng `rounded-full px-5 py-4` để cao bằng ô nhập.

## 7. Việc còn lại / điểm cần lưu ý

- **Type `ChatMessage` đang trùng lặp cục bộ** ở `ChatbotPage`, `MessageList`, `MessageBubble`. Nên gom về một type chung (vd `types/chatbot/`) khi chốt.
- **Chưa tách `ChatInput`**: ô nhập + nút Gửi đang nằm inline trong `ChatbotPage`.
- **Chưa tách `EmptyState`**: khối chào đang viết trực tiếp trong `MessageList` (tách khi cần tái dùng).
- **Chưa nối API**: `llm_response` (message của bot) chưa được dùng; `api/chatbot.ts` chưa có.
- **Màu chữ khối chào cứng theo dark**: `text-slate-200` chỉ đẹp trên nền tối; ở light mode gần như tàng hình. Cần thêm `dark:` nếu chạy cả hai theme.
- Chưa có: nút like/copy/retry, mic, `+`, "Tự động", tab "Cuộc trò chuyện / Nhiệm vụ".
