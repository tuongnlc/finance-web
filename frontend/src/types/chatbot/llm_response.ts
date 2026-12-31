// Event stream từ API LLM (/api/llm/chat) — mỗi dòng NDJSON là một event.

// Một bước của chat agent đang chạy.
export type ChatStatusEvent = {
  type: 'status'
  step: string
  message: string
}

// Câu trả lời cuối cùng của chat agent.
export type ChatFinalEvent = {
  type: 'final'
  answer: string
}

// Lỗi khi gọi LLM giữa chừng.
export type ChatErrorEvent = {
  type: 'error'
  message: string
}

export type ChatEvent = ChatStatusEvent | ChatFinalEvent | ChatErrorEvent
