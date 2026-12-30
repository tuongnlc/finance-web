import type { Conversation } from '../types/chatbot/conversation'
import type { Message } from '../types/chatbot/message'
import type { ChatSession } from '../types/chatbot/session'

const API_BASE = '/api/chatbot'

type CreateConversationParams = {
  id: string
}

type CreateSessionParams = {
  id: string
  conversation_id: string
}

type CreateMessageParams = {
  id: string
  conversation_id: string
  content: string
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

// Lưu một tin nhắn của user; `id` do client sinh, gắn với `conversation_id`.
export async function createMessage({
  id,
  conversation_id,
  content,
}: CreateMessageParams): Promise<Message> {
  const res = await fetch(`${API_BASE}/messages`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id, conversation_id, content }),
  })
  if (!res.ok) {
    throw new Error(`Lưu tin nhắn thất bại (${res.status})`)
  }
  return (await res.json()) as Message
}
