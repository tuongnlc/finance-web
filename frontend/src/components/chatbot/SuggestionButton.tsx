// Danh sách câu hỏi gợi ý hiển thị dưới khung chat.
const SUGGESTION_QUESTIONS: string[] = [
  'Tin tức thị trương nổi bật ngày hôm nay ',
  'So sánh hai mã cổ phiếu PVT và HPG',
  
]

// Cụm nút gợi ý dạng chip. Chỉ báo click ra ngoài, không chứa logic chat.
type SuggestionButtonProps = {
  onSelect: (label: string) => void
  disabled?: boolean
}

function SuggestionButton({ onSelect, disabled = false }: SuggestionButtonProps) {
  return (
    <div className="flex flex-wrap justify-center gap-2">
      {SUGGESTION_QUESTIONS.map((label) => (
        <button
          key={label}
          type="button"
          onClick={() => onSelect(label)}
          disabled={disabled}
          className="flex w-[calc((100%_-_1rem)/3)] items-center justify-center rounded-full border border-slate-300 px-3 py-2 text-center text-[11px] text-slate-700 transition-colors hover:border-violet-500 hover:text-violet-600 disabled:cursor-not-allowed disabled:opacity-50 dark:border-slate-600 dark:text-slate-200 dark:hover:border-violet-500 dark:hover:text-violet-400"
        >
          {label}
        </button>
      ))}
    </div>
  )
}

export default SuggestionButton
