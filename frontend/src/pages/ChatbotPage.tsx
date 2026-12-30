import { useState, type KeyboardEvent } from 'react'
import MessageList from '../components/chatbot/MessageList'
import { createConversation, createMessage, createSession } from '../api/chatbot'
import type { ChatMessage } from '../types/chatbot/ui_messages'

// Trả lời mặc định (mock) cho tới khi nối API thật.
function getDefaultReply(userText: string): string {
  return `Mình đã nhận: "${userText}". Phần AI response sẽ được nâng cấp sớm thôi`
}

function ChatbotPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]) // set state cho tin nhắn chat
  const [input, setInput] = useState('') //
  const [sessionId, setSessionId] = useState<string | null>(null) // phiên chat đã tạo ở backend
  const [conversationId, setConversationId] = useState<string | null>(null) // conversation gắn với phiên chat
  const [sending, setSending] = useState(false) // đang gọi API (chặn gửi trùng)
  const [error, setError] = useState<string | null>(null)
  const isEmpty = messages.length === 0

  async function handleSend() {
    const text = input.trim()
    if (!text || sending) return

    // Optimistic: hiện tin nhắn ngay, không chờ API.
    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role: 'user', content: text },
      { id: crypto.randomUUID(), role: 'bot', content: getDefaultReply(text) },
    ])
    setInput('') // reset input sau khi gửi
    setSending(true)
    setError(null)

    try {
      // Tin đầu tiên: tạo conversation rồi session qua backend (chỉ một lần/phiên).
      let currentConversationId = conversationId
      if (sessionId === null) {
        const conversation = await createConversation({ id: crypto.randomUUID() })
        const session = await createSession({
          id: crypto.randomUUID(),
          conversation_id: conversation.id,
        })
        currentConversationId = conversation.id
        setConversationId(conversation.id)
        setSessionId(session.id)
      }

      // Không có conversation_id thì không lưu được tin nhắn.
      if (currentConversationId === null) return

      // Chỉ lưu tin nhắn của user xuống DB, bỏ qua reply bot.
      try {
        await createMessage({
          id: crypto.randomUUID(),
          conversation_id: currentConversationId,
          content: text,
        })
      } catch {
        // Message vẫn hiển thị trên UI (optimistic), chỉ báo lỗi lưu.
        setError('Không lưu được tin nhắn, vui lòng thử lại.')
      }
    } catch {
      setError('Không tạo được phiên chat, vui lòng thử lại.')
    } finally {
      setSending(false)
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
        className={`mx-auto mt-4 flex w-full max-w-3xl flex-1 flex-col overflow-hidden${
          isEmpty ? ' justify-center' : ''
        }`}
      >
        <MessageList messages={messages} />

        <div className="p-3">
          {error && (
            <p className="mx-auto mb-2 max-w-2xl text-sm text-red-600 dark:text-red-400">
              {error}
            </p>
          )}
          <div className="mx-auto flex w-full max-w-2xl items-center gap-2">
            <input
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Nhập tin nhắn..."
              className="flex-1 rounded-full border border-slate-300 bg-transparent px-5 py-4 text-sm text-slate-900 outline-none focus:border-violet-500 dark:border-slate-600 dark:text-white"
            />
            <button
              type="button"
              onClick={handleSend}
              disabled={sending || input.trim() === ''}
              className="rounded-full bg-violet-600 px-5 py-4 text-sm font-medium text-white transition-colors hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Gửi
            </button>
          </div>
        </div>
      </div>
    </section>
  )
}

export default ChatbotPage
