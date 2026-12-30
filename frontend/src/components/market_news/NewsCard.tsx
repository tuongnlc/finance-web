import type { NewspaperSummary } from '../../types/market_news/news'

// Props: dữ liệu mà component này nhận từ bên ngoài
type NewsCardProps = {
  article: NewspaperSummary
  onDelete: (url: string) => void
  isDeleting?: boolean
}

function NewsCard({ article, onDelete, isDeleting = false }: NewsCardProps) {
  return (
    <article className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-900">
      <h2 className="font-semibold text-slate-900 dark:text-white">
        {article.newspaper_title}
      </h2>
      <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
        {article.newspaper_summary}
      </p>
      <button
        type="button"
        onClick={() => onDelete(article.newspaper_url)}
        disabled={isDeleting}
        aria-label={`Xoá bài: ${article.newspaper_title ?? article.newspaper_url}`}
        className="mt-3 rounded-md border border-red-200 px-3 py-1 text-sm font-medium text-red-600 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-50 dark:border-red-900 dark:text-red-400 dark:hover:bg-red-950"
      >
        {isDeleting ? 'Đang xoá...' : 'Xoá'}
      </button>
    </article>
  )
}

export default NewsCard
