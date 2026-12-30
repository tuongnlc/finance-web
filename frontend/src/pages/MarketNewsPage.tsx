import { useEffect, useState } from 'react'
import NewsCard from '../components/market_news/NewsCard'
import { fetchLatestNewspaperSummaries } from '../api/marketNews'
import type { NewspaperSummary } from '../types/market_news/news'

function MarketNewsPage() {
  const [articles, setArticles] = useState<NewspaperSummary[]>([])

  useEffect(() => {
    fetchLatestNewspaperSummaries().then(setArticles)
  }, []) // Only fetch once when user first visits the page

  return (
    <section className="p-6">
      <h1 className="text-xl font-semibold text-slate-900 dark:text-white">
        Tin tức thị trường
      </h1>
      <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {articles.map((article) => (
          <NewsCard key={article.newspaper_url} article={article} />
        ))}
      </div>
    </section>
  )
}

export default MarketNewsPage
