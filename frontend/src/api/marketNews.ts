import type { NewspaperSummary } from '../types/market_news/news'

const API_BASE = '/api/market-news'

// Ngày theo giờ máy (không qua UTC để tránh lệch ngày).
function toIsoDate(date: Date): string {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

// Khoảng ngày mặc định: 3 ngày gần nhất (hôm nay và 2 ngày trước, theo giờ máy).
export function defaultDateRange(): { dateFrom: string; dateTo: string } {
  const today = new Date()
  const from = new Date()
  from.setDate(today.getDate() - 2)
  return { dateFrom: toIsoDate(from), dateTo: toIsoDate(today) }
}

type FetchNewspaperSummariesParams = {
  dateFrom?: string
  dateTo?: string
  limit?: number
}

// Lấy `limit` tin trong khoảng ngày (1 request).
// Bỏ trống `dateFrom`/`dateTo` -> mặc định 3 ngày gần nhất; truyền '' để bỏ hẳn một phía.
export async function fetchLatestNewspaperSummaries({
  dateFrom,
  dateTo,
  limit = 50,
}: FetchNewspaperSummariesParams = {}): Promise<NewspaperSummary[]> {
  const defaults = defaultDateRange()
  const from = dateFrom ?? defaults.dateFrom
  const to = dateTo ?? defaults.dateTo

  const params = new URLSearchParams({ limit: String(limit) })
  if (from) params.set('date_from', from)
  if (to) params.set('date_to', to)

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
