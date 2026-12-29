import { newsArticles } from '../data/news'
import NewsCard from '../components/market_news/NewsCard'

function MarketNewsPage() {
  return (
    <section className="p-6">
      <h1 className="text-xl font-semibold text-slate-900 dark:text-white">
        Tin tức thị trường
      </h1>
      <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {newsArticles.map((article) => (
          <NewsCard key={article.url} article={article} />
        ))}
      </div>
    </section>
  )
}

export default MarketNewsPage
