import { useEffect, useRef } from 'react'
import MessageBubble from './MessageBubble'
import type { ChatMessage } from '../../types/chatbot/ui_messages'

type MessageListProps = {
  messages: ChatMessage[]
}

function MessageList({ messages }: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null)

  // Cuộn xuống cuối mỗi khi có tin mới.
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length])

  if (messages.length === 0) {
    return (
      <div className="mb-6 text-center">
        <p className="text-3xl text-slate-200">
          Chúng ta nên bắt đầu từ đâu nhỉ?
        </p>
      </div>
    )
  }

  return (
    <div className="flex flex-1 flex-col gap-4 overflow-y-auto p-4">
      {messages.map((message) => (
        <MessageBubble
          key={message.id}
          role={message.role}
          content={message.content}
        />
      ))}
      {/* Điểm neo để cuộn tới cuối danh sách. */}
      <div ref={bottomRef} />
    </div>
  )
}

export default MessageList
