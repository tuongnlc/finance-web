import type { ChatEvent } from '../types/chatbot/llm_response'

const API_BASE = '/api/llm'

type SendChatParams = {
  question: string
  onEvent: (event: ChatEvent) => void
}

// Gửi câu hỏi tới endpoint chat của LLM, đọc stream NDJSON và phát từng event
// (status của mỗi bước / final answer / error) qua ``onEvent``.
export async function sendChat({
  question,
  onEvent,
}: SendChatParams): Promise<void> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  if (!res.ok || res.body === null) {
    throw new Error(`Gửi câu hỏi thất bại (${res.status})`)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  // Đọc từng chunk, tách theo dấu xuống dòng; phần dư giữ lại cho chunk sau
  // vì một event có thể bị cắt ngang giữa hai chunk.
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() ?? ''
    for (const line of lines) {
      emitLine(line, onEvent)
    }
  }
  // Xử lý dòng cuối nếu backend không kết thúc bằng xuống dòng.
  emitLine(buffer, onEvent)
}

function emitLine(line: string, onEvent: (event: ChatEvent) => void) {
  const trimmed = line.trim()
  if (trimmed === '') return
  onEvent(JSON.parse(trimmed) as ChatEvent)
}
