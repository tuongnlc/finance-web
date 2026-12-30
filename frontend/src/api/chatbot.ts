import type { Conversation } from '../types/chatbot/conversation'
import type { ChatSession } from '../types/chatbot/session'

const API_BASE = '/api/chatbot'

type CreateConversationParams = {
  id: string
}

type CreateSessionParams = {
  id: string
  conversation_id: string
}

// Tạo cuộc trò chuyện mới; `id` do client sinh.
export async function createConversation({
  id,
}: CreateConversationParams): Promise<Conversation> {
  const res = await fetch(`${API_BASE}/conversations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id }),
  })
  if (!res.ok) {
    throw new Error(`Tạo conversation thất bại (${res.status})`)
  }
  return (await res.json()) as Conversation
}

// Tạo phiên chat mới; `id` do client sinh, gắn với `conversation_id`.
export async function createSession({
  id,
  conversation_id,
}: CreateSessionParams): Promise<ChatSession> {
  const res = await fetch(`${API_BASE}/sessions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id, conversation_id }),
  })
  if (!res.ok) {
    throw new Error(`Tạo session thất bại (${res.status})`)
  }
  return (await res.json()) as ChatSession
}
