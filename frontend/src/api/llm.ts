import type { ChatOutput } from '../types/chatbot/llm_response'

const API_BASE = '/api/llm'

type SendChatParams = {
  question: string
}

// Gửi câu hỏi tới endpoint chat của LLM và nhận kết quả.
export async function sendChat({ question }: SendChatParams): Promise<ChatOutput> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  if (!res.ok) {
    throw new Error(`Gửi câu hỏi thất bại (${res.status})`)
  }
  return (await res.json()) as ChatOutput
}
