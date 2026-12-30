// Tin nhắn — khớp DTO MessageResponse của backend.
export type Message = {
  id: string
  conversation_id: string
  space_id: string | null
  user_id: string | null
  created_timestamp: number | null
  message_url: string | null
  status: string | null
  content: string | null
  created_at: string | null
}
