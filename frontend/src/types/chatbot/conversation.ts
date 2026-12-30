// Cuộc trò chuyện — khớp DTO ConversationResponse của backend.
export type Conversation = {
  id: string
  space_id: string | null
  user_id: string | null
  created_timestamp: number | null
  status: string | null
  created_at: string | null
  session_id: string | null
  title: string | null
}
