import { useState, type KeyboardEvent } from 'react'
import MessageList from '../components/chatbot/MessageList'
import { createConversation, createMessage, createSession } from '../api/chatbot'
import { sendChat } from '../api/llm'
import type { ChatMessage } from '../types/chatbot/ui_messages'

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

    // Optimistic: hiện tin nhắn của user ngay, không chờ API.
    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role: 'user', content: text },
    ])
    setInput('') // reset input sau khi gửi
    setSending(true)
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
        setSending(false)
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

    // Gọi LLM và show kết quả (str(json)) ra UI.
    try {
      const reply = await sendChat({ question: text })
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: 'bot',
          content: JSON.stringify(reply, null, 2),
        },
      ])
    } catch {
      setError('Không gọi được LLM, vui lòng thử lại.')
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
          {sending && (
            <p className="mx-auto mb-2 max-w-2xl text-sm text-slate-400 dark:text-slate-500">
              Đang trả lời...
            </p>
          )}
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
