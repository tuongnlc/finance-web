import type { NewspaperSummary } from '../types/market_news/news'

const API_BASE = '/api/market-news'

// Ngày theo giờ máy (không qua UTC để tránh lệch ngày).
function toIsoDate(date: Date): string {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

// Lấy `limit` tin mới nhất trong `days` ngày gần nhất (1 request).
export async function fetchLatestNewspaperSummaries(
  days = 7,
  limit = 50,
): Promise<NewspaperSummary[]> {
  const dateTo = new Date()
  const dateFrom = new Date()
  dateFrom.setDate(dateFrom.getDate() - (days - 3))

  const params = new URLSearchParams({
    date_from: toIsoDate(dateFrom),
    date_to: toIsoDate(dateTo),
    limit: String(limit),
  })

  const res = await fetch(`${API_BASE}/newspaper-summaries/by-date-range?${params.toString()}`)
  if (!res.ok) {
    throw new Error(`Gọi API newspaper-summaries thất bại (${res.status})`)
  }
  return (await res.json()) as NewspaperSummary[]
}

// Xoá các bản ghi có `newspaper_url` khớp `url` (backend trả 204, không có body).
export async function deleteNewspaperSummaryByUrl(url: string): Promise<void> {
  const params = new URLSearchParams({ url }) // return correct format query string
  const res = await fetch(`${API_BASE}/newspaper-summaries?${params.toString()}`, {
    method: 'DELETE',
  })
  if (!res.ok) {
    throw new Error(`Xoá newspaper-summaries thất bại (${res.status})`)
  }
}
