# Date Range Filter — Cơ chế hoạt động

Tài liệu này giải thích component **`DateRangeFilter`** dùng để lọc tin theo **khoảng ngày**: nó nhận gì, phát ra gì, vì sao nó **không** tự gọi API, và cách trang **Tin tức thị trường** (`/tin-tuc`) ghép nối với nó.

## 1. Tổng quan luồng dữ liệu

Có **hai luồng tách biệt** cùng đổ về một nguồn dữ liệu duy nhất ở page:

```
(1) Mở /tin-tuc  — load mặc định 3 ngày, KHÔNG qua filter
        │
        ▼
MarketNewsPage.tsx     range = defaultDateRange()   (hôm nay + 2 ngày trước)
        │  useEffect phụ thuộc [range]
        ▼
api/marketNews.ts      fetchLatestNewspaperSummaries(range)
        │  GET /api/market-news/newspaper-summaries/by-date-range?...
        ▼
backend router → service → repository   (đọc bảng market_news.newspaper_topic_tagging)
        │
        ▼
setArticles(data)  →  React render <NewsCard>

(2) Người dùng đổi ngày rồi bấm "Áp dụng"
        │
        ▼
DateRangeFilter.tsx    giữ draftDate (2 ô input), KHÔNG gọi API
        │  onApply(draftDate)
        ▼
MarketNewsPage.tsx     setRange(draftDate)  →  range đổi
        │  useEffect([range]) chạy lại
        ▼
   (quay lại fetch như luồng 1)
```

Điểm quan trọng: **`DateRangeFilter` không gọi API và không giữ dữ liệu**. Nó chỉ là ô nhập **phát `range` ra ngoài** khi bấm "Áp dụng"; page mới là nơi fetch và giữ danh sách.

## 2. Các file liên quan

| File | Vai trò |
|---|---|
| `frontend/src/components/filters/DateRangeFilter.tsx` | Component filter: 2 ô ngày + nút "Áp dụng"; phát `range` qua `onApply` |
| `frontend/src/pages/MarketNewsPage.tsx` | Giữ state `range`/`articles`/`loading`/`error`; fetch theo `range` |
| `frontend/src/api/marketNews.ts` | `fetchLatestNewspaperSummaries()` + `defaultDateRange()` |
| `frontend/src/types/filters.ts` | Kiểu `DateRange` dùng chung |
| `backend/modules/market_news/router.py` | Endpoint `GET /newspaper-summaries/by-date-range` (giữ nguyên) |

## 3. Chi tiết từng bước

### a) `DateRangeFilter.tsx` — component "thuần", chỉ phát giá trị

Props:

| Prop | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|
| `value` | `DateRange` | Có | Khoảng ngày **đang áp dụng**; dùng để prefill 2 ô input |
| `onApply` | `(range: DateRange) => void` | Có | Gọi khi bấm "Áp dụng"; phát khoảng ngày ra cho page |
| `loading` | `boolean` | Không | `true` → disable nút để tránh bấm trùng |
| `label` | `string` | Không | Nhãn tiêu đề (hiện **chưa dùng**) |

```tsx
const [draftDate, setDraftDate] = useState<DateRange>(value) // 2 ô input đang gõ
...
<input value={draftDate.dateFrom}
  onChange={(e) => setDraftDate((d) => ({ ...d, dateFrom: e.target.value }))} />
<button onClick={() => onApply(draftDate)} disabled={loading}>Áp dụng</button>
```

- **`draftDate` tách khỏi `value`**: gõ ngày chỉ đổi `draftDate` (chưa fetch). Phải bấm "Áp dụng" mới gọi `onApply(draftDate)` → đó là lý do filter "chỉ hoạt động khi bấm".
- **`onChange` chỉ cập nhật state**, không gọi API — nên gõ ngày không spam request.
- **`type="button"`** và **`disabled={loading}`**: tránh submit form, và khoá nút trong lúc page đang tải.

> Cách đặt style: container dùng `inline-flex` (không phải `flex`) nên hộp **co vừa đúng nội dung**, không giãn hết chiều ngang.

### b) `MarketNewsPage.tsx` — nơi giữ dữ liệu và fetch

State chính:

```tsx
const [range, setRange] = useState<DateRange>(() => defaultDateRange()) // mặc định 3 ngày
const [articles, setArticles] = useState<NewspaperSummary[]>([])
const [loading, setLoading] = useState(true)
const [error, setError] = useState<string | null>(null)
```

`useEffect` — chạy khi mở trang **và** mỗi lần `range` đổi:

```tsx
useEffect(() => {
  let cancelled = false
  setLoading(true)
  setError(null)

  fetchLatestNewspaperSummaries(range)
    .then((data) => { if (!cancelled) setArticles(data) })
    .catch(() => { if (!cancelled) setError('Tải dữ liệu thất bại, vui lòng thử lại.') })
    .finally(() => { if (!cancelled) setLoading(false) })

  return () => { cancelled = true }
}, [range])
```

- `useState(() => defaultDateRange())`: `range` khởi tạo = **3 ngày gần nhất** → đây là lý do mở trang là có sẵn dữ liệu, **không cần filter**.
- `useEffect(..., [range])`: chạy lần đầu khi mount (range mặc định) và mỗi lần bấm "Áp dụng" làm `range` đổi.
- Biến `cancelled` + hàm cleanup: nếu `range` đổi nhanh (bấm Áp dụng liên tục), kết quả của request **cũ** về sau sẽ bị **bỏ qua**, không đè lên kết quả mới.
- `.then/.catch/.finally` cập nhật `articles` / `error` / `loading` → React vẽ lại đúng trạng thái.

Ghép filter vào page:

```tsx
<DateRangeFilter value={range} onApply={setRange} loading={loading} />
```

- `onApply={setRange}`: khi filter phát `range` mới, `setRange` đổi state → `useEffect` tự chạy lại.

Phần kết quả render theo thứ tự ưu tiên: **đang tải → lỗi → rỗng → lưới `NewsCard`**.

Nút "Xoá" trên mỗi card vẫn do page xử lý (`handleDelete`): gọi API xoá rồi `setArticles(filter bỏ url)` để cập nhật lưới ngay.

### c) `api/marketNews.ts` — lớp API client

```ts
export function defaultDateRange() {
  const today = new Date()
  const from = new Date()
  from.setDate(today.getDate() - 2)          // 3 ngày: hôm nay, -1, -2
  return { dateFrom: toIsoDate(from), dateTo: toIsoDate(today) }
}

export async function fetchLatestNewspaperSummaries({ dateFrom, dateTo, limit = 50 } = {}) {
  const defaults = defaultDateRange()
  const from = dateFrom ?? defaults.dateFrom
  const to = dateTo ?? defaults.dateTo

  const params = new URLSearchParams({ limit: String(limit) })
  if (from) params.set('date_from', from)
  if (to) params.set('date_to', to)

  const res = await fetch(`${API_BASE}/newspaper-summaries/by-date-range?${params}`)
  if (!res.ok) throw new Error(`Gọi API newspaper-summaries thất bại (${res.status})`)
  return (await res.json()) as NewspaperSummary[]
}
```

- `defaultDateRange()` được **export** để page lấy mốc 3 ngày làm giá trị khởi tạo.
- `dateFrom ?? defaults.dateFrom`: chỉ rơi về mặc định khi tham số là `undefined`. Truyền **chuỗi rỗng `''`** thì **không** lấy mặc định — `if (from)` sẽ bỏ luôn param đó (dùng khi muốn bỏ giới hạn một phía).
- `toIsoDate()` format theo **giờ máy** (`YYYY-MM-DD`), không qua `toISOString()` để tránh lệch ngày do UTC.

### d) Backend — endpoint `by-date-range`

Backend **không đổi** cho filter này: dữ liệu đi router → service → repository như luồng đọc tin thường. Xem chi tiết ở [get_news.MD](../market_news/get_news.MD).

## 4. Hợp đồng API

**`GET /api/market-news/newspaper-summaries/by-date-range`**

| Query | Bắt buộc | Mặc định | Mô tả |
|---|---|---|---|
| `date_from` | Không | — | `publish_date >= date_from` (`YYYY-MM-DD`) |
| `date_to` | Không | — | `publish_date <= date_to` (`YYYY-MM-DD`) |
| `limit` | Không | `50` | Số bản ghi tối đa (1–200), sắp mới nhất trước |

- Bỏ trống một phía → chỉ giới hạn phía còn lại; bỏ trống cả hai → không giới hạn ngày (chỉ còn `limit`).
- **Response:** `list[NewspaperSummaryResponse]`, sắp `publish_date` giảm dần.
- Sai định dạng ngày hoặc `limit` ngoài 1–200 → `422`.

## 5. Tái sử dụng ở page khác

`DateRangeFilter` không gắn với market-news, nên page khác dùng lại như sau:

1. Giữ một state khoảng ngày **đang áp dụng**:
   ```tsx
   const [range, setRange] = useState<DateRange>(() => defaultDateRange())
   ```
2. Một `useEffect([range])` gọi API riêng của page đó, cập nhật state danh sách.
3. Render filter và truyền state:
   ```tsx
   <DateRangeFilter value={range} onApply={setRange} loading={loading} />
   ```

Page quyết định **gọi API nào** và **giữ dữ liệu gì**; component chỉ lo phần chọn ngày + nút "Áp dụng".

## 6. Điểm cần lưu ý

- **Hai luồng tách biệt:** mở trang tự load 3 ngày (do page), filter chỉ tác động khi bấm "Áp dụng".
- **Bấm "Áp dụng" mà không sửa gì:** nếu `draftDate` vẫn cùng tham chiếu với `range` (chưa sửa) thì React bỏ qua, **không fetch lại**; nhưng nếu đã sửa rồi trả về giá trị cũ, `draftDate` là object mới nên **vẫn fetch lại**.
- **Áp dụng với ô rỗng:** truyền `''` → **không** rơi về mặc định 3 ngày (vì `''` khác `undefined`) → phía đó không bị giới hạn ngày.
- **Giới hạn 200:** backend chặn `limit` tối đa 200, nên khoảng ngày quá rộng có thể bị cắt bớt kết quả.
- **Chống đè kết quả:** biến `cancelled` trong `useEffect` đảm bảo request cũ không ghi đè khi `range` đổi nhanh.
- **`label` chưa dùng:** prop còn khai báo trong type nhưng phần hiển thị nhãn đang bị comment.
