// Tin nhắn hiển thị trên UI (user/bot) — khác với DTO Message của backend.
export type ChatMessage = {
  id: string
  role: 'user' | 'bot'
  content: string
}


