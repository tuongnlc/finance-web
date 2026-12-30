import { useEffect, useState } from 'react'
import NewsCard from '../components/market_news/NewsCard'
import { deleteNewspaperSummaryByUrl, fetchLatestNewspaperSummaries } from '../api/marketNews'
import type { NewspaperSummary } from '../types/market_news/news'

function MarketNewsPage() {
  const [articles, setArticles] = useState<NewspaperSummary[]>([])
  const [deletingUrl, setDeletingUrl] = useState<string | null>(null)

  useEffect(() => {
    fetchLatestNewspaperSummaries().then(setArticles)
  }, []) // Only fetch once when user first visits the page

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
      <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {articles.map((article) => (
          <NewsCard
            key={article.newspaper_url}
            article={article}
            onDelete={handleDelete}
            isDeleting={deletingUrl === article.newspaper_url}
          />
        ))}
      </div>
    </section>
  )
}

export default MarketNewsPage
