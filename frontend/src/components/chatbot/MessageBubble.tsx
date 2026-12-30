// Một bong bóng tin nhắn: câu hỏi của user (bên phải, có nền) hoặc
// câu trả lời của LLM (bên trái, chỉ chữ). Nút like/copy chưa làm.
type MessageBubbleProps = {
  role: 'user' | 'bot'
  content: string
}

function MessageBubble({ role, content }: MessageBubbleProps) {
  const isUser = role === 'user'

  return (
    <div className={isUser ? 'flex justify-end' : 'flex justify-start'}>
      {isUser ? (
        // User: bong bóng có nền, căn phải.
        <div className="max-w-[75%] whitespace-pre-wrap break-words rounded-2xl bg-slate-200 px-4 py-2.5 text-slate-900 dark:bg-slate-800 dark:text-white">
          {content}
        </div>
      ) : (
        // LLM: chỉ chữ, không nền, căn trái.
        <div className="max-w-[75%] whitespace-pre-wrap break-words text-slate-800 dark:text-slate-100">
          {content}
        </div>
      )}
    </div>
  )
}

export default MessageBubble
