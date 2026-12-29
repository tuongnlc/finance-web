import type { NewsSummary } from '../../types/market_news/news'

// Props: dữ liệu mà component này nhận từ bên ngoài
type NewsCardProps = {
  article: NewsSummary
}

function NewsCard({ article }: NewsCardProps) {
  return (
    <article className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-900">
      <h2 className="font-semibold text-slate-900 dark:text-white">
        {article.title}
      </h2>
      <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
        {article.newspaper_summary}
      </p>
    </article>
  )
}

export default NewsCard
