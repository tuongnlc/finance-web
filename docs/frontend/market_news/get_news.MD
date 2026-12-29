# Frontend lấy tin tức thị trường — Cơ chế hoạt động

Tài liệu này giải thích cách trang **Tin tức thị trường** (`/tin-tuc`) lấy dữ liệu từ backend và hiển thị lên UI: dữ liệu đi qua những file nào, gọi API nào, và các điểm cần lưu ý.

## 1. Tổng quan luồng dữ liệu

```
Người dùng mở /tin-tuc
        │
        ▼
MarketNewsPage.tsx        ← state `articles` + useEffect khi mount
        │  gọi
        ▼
api/marketNews.ts         ← fetchLatestNewspaperSummaries()  (1 request)
        │  GET /api/market-news/newspaper-summaries/by-date-range
        ▼
backend router.py         ← list_newspaper_summaries_by_date_range()
        │
        ▼
backend service.py        ← list_by_date_range()
        │
        ▼
backend repository.py     ← list_by_date_range()  (SQLAlchemy, order desc + limit)
        │  đọc bảng market_news.newspaper_topic_tagging
        ▼
Trả về list[NewspaperSummaryResponse]  →  setArticles()  →  render <NewsCard>
```

Điểm quan trọng: frontend **không** giữ dữ liệu mẫu (mock) nữa. Toàn bộ tin lấy từ DB qua backend, chỉ gọi **1 lần** mỗi khi mở trang.

## 2. Các file liên quan

| File | Vai trò |
|---|---|
| `frontend/src/pages/MarketNewsPage.tsx` | Trang `/tin-tuc`; giữ state `articles`, gọi API khi mount, render lưới tin |
| `frontend/src/api/marketNews.ts` | Lớp API client; biết gọi endpoint nào và cách dựng query |
| `frontend/src/types/market_news/news.ts` | Kiểu `NewspaperSummary` — khớp với DTO backend |
| `frontend/src/components/market_news/NewsCard.tsx` | Hiển thị một bài báo |
| `backend/modules/market_news/router.py` | Khai báo endpoint HTTP |
| `backend/modules/market_news/service.py` | Nghiệp vụ (làm việc với domain object) |
| `backend/modules/market_news/repository.py` | Truy vấn DB (SQLAlchemy) |
| `frontend/vite.config.ts` | Proxy `/api` → `http://localhost:8000` khi chạy dev |

## 3. Chi tiết từng bước

### a) `MarketNewsPage.tsx` — nơi dữ liệu được "giữ"

```tsx
const [articles, setArticles] = useState<NewspaperSummary[]>([])

useEffect(() => {
  fetchLatestNewspaperSummaries().then(setArticles)
}, [])
```

- `articles`: mảng bài báo để render. Ban đầu rỗng `[]` → lưới trắng lúc mới mở.
- `useEffect(..., [])`: chạy **đúng 1 lần** sau khi trang hiển thị.
- `fetchLatestNewspaperSummaries()` trả về `Promise`; `.then(setArticles)` bỏ kết quả vào state → React vẽ lại lưới.
- `articles.map(...)` render mỗi phần tử thành một `<NewsCard>`, dùng `newspaper_url` làm `key`.

Chỗ này **cố tình tối giản**: không có `catch`, không trạng thái `loading`. Nếu API lỗi, `.then` không chạy → `articles` giữ rỗng → lưới trắng (sẽ xử lý sau).

### b) `api/marketNews.ts` — lớp API client

```ts
export async function fetchLatestNewspaperSummaries(days = 7, limit = 50) {
  const dateTo = new Date()
  const dateFrom = new Date()
  dateFrom.setDate(dateFrom.getDate() - (days - 1))

  const params = new URLSearchParams({
    date_from: toIsoDate(dateFrom),
    date_to: toIsoDate(dateTo),
    limit: String(limit),
  })

  const res = await fetch(`${API_BASE}/newspaper-summaries/by-date-range?${params}`)
  if (!res.ok) throw new Error(`Gọi API newspaper-summaries thất bại (${res.status})`)
  return (await res.json()) as NewspaperSummary[]
}
```

- Mặc định lấy **7 ngày** gần nhất, tối đa **50** tin mới nhất.
- `date_from` = hôm nay − (days − 1); `date_to` = hôm nay.
- `toIsoDate()` format theo **giờ máy** (`YYYY-MM-DD`), không qua `toISOString()` để tránh lệch ngày do UTC.
- Mọi request dùng đường dẫn **tương đối** `/api/...` (không hardcode host).

### c) Backend — endpoint `by-date-range`

`Dòng dữ liệu` sau khi tới router sẽ đi qua service rồi repository:

- Router ([router.py](../../../backend/modules/market_news/router.py)): nhận `date_from`, `date_to` (optional, kiểu `date` → FastAPI tự validate + trả 422 nếu sai định dạng) và `limit` (mặc định 50, trong khoảng 1–200).
- Service ([service.py](../../../backend/modules/market_news/service.py)): `list_by_date_range()` chỉ chuyển tiếp xuống repository.
- Repository ([repository.py](../../../backend/modules/market_news/repository.py)): dựng câu `SELECT`, chỉ thêm điều kiện `>=` / `<=` cho phía nào được truyền, `ORDER BY publish_date DESC`, rồi `.limit(limit)`.

> Lưu ý: endpoint `/newspaper-summaries/by-field` **không còn** nhận `field=publish_date` (lọc theo ngày đã tách sang `by-date-range`). Hiện `/by-field` chỉ còn hỗ trợ `stock_analysis_type` và `stocks_mention`.

### d) `types/market_news/news.ts` — kiểu dữ liệu

`NewspaperSummary` mô tả đúng các field backend trả về (tên field trùng khớp DTO `NewspaperSummaryResponse`):

```ts
export type NewspaperSummary = {
  newspaper_url: string
  newspaper_title: string | null
  publish_date: string | null
  stocks_mention: string[] | null
  main_topic: string[] | null
  person_mention: string[] | null
  funds_mention: string[] | null
  stock_analysis_type: string | null
  newspaper_summary: string | null
  sentiment_analysis: string | null
}
```

`NewsCard` đang hiển thị `newspaper_title` và `newspaper_summary`. Nhiều field có thể là `null`; hiện chưa có fallback nên sẽ để trống (sửa sau).

## 4. Hợp đồng API

**`GET /api/market-news/newspaper-summaries/by-date-range`**

| Query | Bắt buộc | Mặc định | Mô tả |
|---|---|---|---|
| `date_from` | Không | — | `publish_date >= date_from` (`YYYY-MM-DD`) |
| `date_to` | Không | — | `publish_date <= date_to` (`YYYY-MM-DD`) |
| `limit` | Không | `50` | Số bản ghi tối đa (1–200), sắp mới nhất trước |

- Bỏ trống cả `date_from` lẫn `date_to` → không giới hạn khoảng ngày (chỉ còn `limit`).
- **Response:** `list[NewspaperSummaryResponse]` (mảng), sắp xếp `publish_date` giảm dần.
- Sai định dạng ngày → `422`; `limit` ngoài khoảng → `422`.

Kiểm tra nhanh bằng curl:

```bash
curl "http://localhost:8000/api/market-news/newspaper-summaries/by-date-range?date_from=2026-12-23&date_to=2026-12-29&limit=50"
```

## 5. Ghép nối ở môi trường dev và prod

- **Dev:** Vite chạy cổng `3001`, backend `8000` → khác origin. `vite.config.ts` có `server.proxy` map `/api` → `http://localhost:8000`, nên frontend gọi `/api/...` là tới backend. (Proxy **chỉ** dùng ở dev.)
- **Prod:** `npm run build` đổ file tĩnh vào `backend/static` và FastAPI phục vụ cả static lẫn API **cùng origin**. Frontend gọi `/api/...` tương đối nên trỏ thẳng host hiện tại — không cần proxy, không vướng CORS.

## 6. Điểm cần lưu ý

- **Lưới trắng khi không có dữ liệu:** trang chỉ lấy tin trong 7 ngày gần nhất. Nếu khoảng đó không có bài nào (hoặc API lỗi), lưới sẽ trắng — chưa có thông báo trạng thái rỗng/lỗi.
- **Không có xử lý lỗi:** `.then()` không có `.catch()`; API lỗi sẽ không cập nhật state.
- **Chỉ 1 request:** khác với cách cũ (gọi 7 lần theo từng ngày), giờ dùng endpoint khoảng ngày nên mỗi lần mở trang chỉ có 1 request.
