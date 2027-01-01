import { useState, type KeyboardEvent } from 'react'
import MessageList from '../components/chatbot/MessageList'
import SuggestionButton from '../components/chatbot/SuggestionButton'
import { createConversation, createMessage, createSession } from '../api/chatbot'
import { sendChat } from '../api/llm'
import type { ChatMessage } from '../types/chatbot/ui_messages'

function ChatbotPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]) // set state cho tin nhắn chat
  const [input, setInput] = useState('') //
  const [sessionId, setSessionId] = useState<string | null>(null) // phiên chat đã tạo ở backend
  const [conversationId, setConversationId] = useState<string | null>(null) // conversation gắn với phiên chat
  const [status, setStatus] = useState<string | null>(null) // text bước agent đang chạy (null = rảnh)
  const [error, setError] = useState<string | null>(null)
  const isEmpty = messages.length === 0

  async function handleSend() {
    const text = input.trim()
    if (!text || status !== null) return

    // Optimistic: hiện tin nhắn của user ngay, không chờ API.
    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role: 'user', content: text },
    ])
    setInput('') // reset input sau khi gửi
    setStatus('Đang trả lời...')
    setError(null)

    // Tin đầu tiên: tạo conversation rồi session qua backend (chỉ một lần/phiên).
    let currentConversationId = conversationId
    if (sessionId === null) {
      try {
        const conversation = await createConversation({ id: crypto.randomUUID() })
        const session = await createSession({
          id: crypto.randomUUID(),
          conversation_id: conversation.id,
        })
        currentConversationId = conversation.id
        setConversationId(conversation.id)
        setSessionId(session.id)
      } catch {
        setError('Không tạo được phiên chat, vui lòng thử lại.')
        setStatus(null)
        return
      }
    }

    // Ghi message xuống DB song song với việc gọi LLM (không chặn nhau).
    const savedMessage =
      currentConversationId === null
        ? Promise.resolve()
        : createMessage({
            id: crypto.randomUUID(),
            conversation_id: currentConversationId,
            content: text,
          })
    // Lỗi lưu DB chỉ báo, không ảnh hưởng tới câu trả lời của LLM.
    savedMessage.catch(() =>
      setError('Không lưu được tin nhắn, vui lòng thử lại.'),
    )

    // Gọi LLM: nhận stream tiến trình từng bước, cập nhật `status`; khi có event
    // "final" thì append câu trả lời vào khung chat.
    let answer = ''
    try {
      await sendChat({
        question: text,
        onEvent: (event) => {
          if (event.type === 'status') {
            setStatus(event.message)
          } else if (event.type === 'final') {
            answer = event.answer
          } else {
            setError(event.message)
          }
        },
      })
      if (answer !== '') {
        setMessages((prev) => [
          ...prev,
          { id: crypto.randomUUID(), role: 'bot', content: answer },
        ])
      }
    } catch {
      setError('Không gọi được LLM, vui lòng thử lại.')
    } finally {
      setStatus(null)
    }
  }

  // Enter để gửi, Shift+Enter để xuống dòng.
  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      handleSend()
    }
  }

  return (
    <section className="flex h-[calc(100svh_-_3.5rem)] flex-col p-6">
      <div
        className={`relative mx-auto mt-4 flex min-h-0 w-full max-w-3xl flex-1 flex-col overflow-hidden${
          isEmpty ? ' justify-center' : ''
        }`}
      >
        <MessageList messages={messages} />

        {/* Ô nhập: lúc mở trang nằm giữa màn hình; sau khi gửi tin đầu tiên thì tụt
            xuống đáy và nổi trên phần trả lời của LLM để cuộn đọc phía sau. */}
        <div
          className={`pointer-events-none absolute inset-x-0 px-3 ${
            isEmpty
              ? 'top-1/2 -translate-y-1/2 bg-gradient-to-b from-transparent via-white to-transparent py-12 dark:via-[#16171d]'
              : 'bottom-0'
          }`}
        >
          <div className="pointer-events-auto mx-auto w-full max-w-2xl pb-6">
            {status !== null && (
              <p className="mb-2 px-4 text-sm text-slate-400 dark:text-slate-500">
                {status}
              </p>
            )}
            {error && (
              <p className="mb-2 px-4 text-sm text-red-600 dark:text-red-400">
                {error}
              </p>
            )}

            {/* Viên thuốc: input + nút gửi nằm chung một khung bo tròn, nền mờ. */}
            <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-white/95 py-2 pr-2 pl-5 shadow-lg backdrop-blur-md dark:border-slate-700 dark:bg-slate-900/95">
              <input
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Nhập tin nhắn..."
                className="flex-1 bg-transparent py-2 text-sm text-slate-900 outline-none placeholder:text-slate-400 dark:text-white dark:placeholder:text-slate-500"
              />
              <button
                type="button"
                onClick={handleSend}
                disabled={status !== null || input.trim() === ''}
                aria-label="Gửi"
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-violet-600 text-white transition-colors hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth={2}
                  className="h-5 w-5"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    d="M12 19V5m0 0l-6 6m6-6l6 6"
                  />
                </svg>
              </button>
            </div>

            {/* Gợi ý chỉ hiện lúc chưa có hội thoại, giống màn hình trống của Gemini. */}
            {isEmpty && (
              <div className="mt-3">
                <SuggestionButton onSelect={setInput} />
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}

export default ChatbotPage
