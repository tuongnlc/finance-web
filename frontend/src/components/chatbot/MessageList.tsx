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
      // Đẩy lời chào lên trên ô nhập đang nằm giữa màn hình.
      <div className="-translate-y-36 text-center">
        <p className="text-xl text-slate-200">
          Chúng ta nên bắt đầu từ đâu nhỉ?
        </p>
      </div>
    )
  }

  return (
    // `min-h-0` bắt buộc: flex item mặc định `min-height:auto` nên sẽ giãn theo nội
    // dung thay vì cuộn, khiến chữ cuối bị cắt và không kéo tới đọc được.
    // `pb-20` chừa đệm đáy ~ chiều cao viên thuốc để dòng cuối cuộn lên trên nó.
    // Ẩn thanh cuộn (`scrollbar-width` cho Firefox, `::-webkit-scrollbar` cho Chrome/Safari)
    // nhưng vẫn cuộn được — giống Gemini.
    <div className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-4 pb-20 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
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
