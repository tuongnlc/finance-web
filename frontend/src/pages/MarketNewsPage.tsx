import { useEffect, useState } from 'react'
import NewsCard from '../components/market_news/NewsCard'
import DateRangeFilter from '../components/filters/DateRangeFilter'
import {
  defaultDateRange,
  deleteNewspaperSummaryByUrl,
  fetchLatestNewspaperSummaries,
} from '../api/marketNews'
import type { NewspaperSummary } from '../types/market_news/news'
import type { DateRange } from '../types/filters'

function MarketNewsPage() {
  // Mặc định 3 ngày gần nhất -> effect bên dưới fetch ngay khi mở trang (không qua filter).
  const [range, setRange] = useState<DateRange>(() => defaultDateRange())
  const [articles, setArticles] = useState<NewspaperSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [deletingUrl, setDeletingUrl] = useState<string | null>(null)

  // Chạy khi mở trang (range mặc định) và mỗi lần user bấm "Áp dụng" (range đổi).
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)

    fetchLatestNewspaperSummaries(range)
      .then((data) => {
        if (!cancelled) setArticles(data)
      })
      .catch(() => {
        if (!cancelled) setError('Tải dữ liệu thất bại, vui lòng thử lại.')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [range])

  async function handleDelete(url: string) {
    if (!window.confirm('Xoá bài này?')) return

    setDeletingUrl(url)
    try {
      await deleteNewspaperSummaryByUrl(url)
      setArticles((prev) => prev.filter((article) => article.newspaper_url !== url))
    } catch {
      window.alert('Xoá thất bại, vui lòng thử lại.')
    } finally {
      setDeletingUrl(null)
    }
  }

  return (
    <section className="p-6">
      <h1 className="text-xl font-semibold text-slate-900 dark:text-white">
        Tin tức thị trường
      </h1>

      <DateRangeFilter value={range} onApply={setRange} loading={loading} />

      <div className="mt-4">
        {loading && (
          <p className="text-sm text-slate-500 dark:text-slate-400">Đang tải...</p>
        )}
        {!loading && error && (
          <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
        )}
        {!loading && !error && articles.length === 0 && (
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Không có bài nào trong khoảng ngày này.
          </p>
        )}
        {!loading && !error && articles.length > 0 && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {articles.map((article) => (
              <NewsCard
                key={article.newspaper_url}
                article={article}
                onDelete={handleDelete}
                isDeleting={deletingUrl === article.newspaper_url}
              />
            ))}
          </div>
        )}
      </div>
    </section>
  )
}

export default MarketNewsPage
