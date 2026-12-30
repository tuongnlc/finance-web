# Nút "Xoá" bài báo — Cơ chế hoạt động

Tài liệu này giải thích cách nút **Xoá** trên mỗi thẻ tin ở trang **Tin tức thị trường** (`/tin-tuc`) hoạt động: bấm nút thì đi qua những file nào, gọi API nào, và vì sao chỉ nút của thẻ đang xoá bị khoá.

## 1. Tổng quan luồng dữ liệu

```
Người dùng bấm nút "Xoá" trên một <NewsCard>
        │
        ▼
NewsCard.tsx              ← onClick gọi onDelete(article.newspaper_url)   (con chỉ "báo")
        │  callback qua props
        ▼
MarketNewsPage.tsx        ← handleDelete(url)                            (cha làm thật)
        │  setDeletingUrl(url)  →  confirm  →  gọi API
        ▼
api/marketNews.ts         ← deleteNewspaperSummaryByUrl(url)
        │  DELETE /api/market-news/newspaper-summaries?url=...
        ▼
backend router.py         ← delete_newspaper_summaries_by_url()  (204 No Content)
        │
        ▼
backend service.py        ← delete_by_url()  →  commit()
        │
        ▼
backend repository.py     ← delete_by_url()  (SQLAlchemy DELETE ... WHERE newspaper_url = :url)
        │  xoá dòng trong bảng market_news.newspaper_topic_tagging
        ▼
Thành công → setArticles(filter bỏ url)  →  React vẽ lại lưới (thẻ biến mất)
```

Điểm quan trọng: `NewsCard` **không** tự xoá dữ liệu. Nó chỉ gọi hàm callback mà cha truyền xuống; cha (`MarketNewsPage`) mới là nơi gọi API và cập nhật state.

## 2. Các file liên quan

| File | Vai trò |
|---|---|
| `frontend/src/components/market_news/NewsCard.tsx` | Chứa `<button>` Xoá; nhận prop `onDelete`, `isDeleting` và gọi callback khi bấm |
| `frontend/src/pages/MarketNewsPage.tsx` | Giữ state `articles` + `deletingUrl`; định nghĩa `handleDelete()` — nơi gọi API thật |
| `frontend/src/api/marketNews.ts` | Lớp API client; `deleteNewspaperSummaryByUrl()` biết gọi endpoint nào |
| `backend/modules/market_news/router.py` | Khai báo endpoint `DELETE /newspaper-summaries` |
| `backend/modules/market_news/service.py` | Nghiệp vụ `delete_by_url()` + `commit()` |
| `backend/modules/market_news/repository.py` | Truy vấn DB `delete_by_url()` (SQLAlchemy) |

## 3. Chi tiết từng bước

### a) `NewsCard.tsx` — nút Xoá (component "hiển thị thuần")

```tsx
<button
  type="button"
  onClick={() => onDelete(article.newspaper_url)}
  disabled={isDeleting}
  aria-label={`Xoá bài: ${article.newspaper_title ?? article.newspaper_url}`}
  className="mt-3 rounded-md border border-red-200 px-3 py-1 text-sm ..."
>
  {isDeleting ? 'Đang xoá...' : 'Xoá'}
</button>
```

- `onClick={() => onDelete(article.newspaper_url)}`: khi bấm, gọi `onDelete` (do cha truyền vào) và truyền URL của bài. Đây là **callback / lifted state**.
- `disabled={isDeleting}`: khoá nút khi cha đang xử lý xoá bài này → tránh gọi xoá trùng lặp.
- `{isDeleting ? 'Đang xoá...' : 'Xoá'}`: đổi chữ trên nút theo trạng thái.
- `type="button"`: tránh vô tình submit form (mặc định `<button>` là `type="submit"`).
- `aria-label`: nhãn cho trình đọc màn hình; `newspaper_title ?? newspaper_url` để có nhãn dự phòng nếu tiêu đề rỗng.

> **`onClick` vs `onDelete`:** `onClick` là event handler **chuẩn của React/DOM** (React tự gọi khi bấm). Còn `onDelete` là **tên prop tự đặt** trong `NewsCardProps`; React không biết nó là gì — cha gán `onDelete={handleDelete}`, con destructure ra cùng tên nên nhận được. Chỉ cần **tên khớp nhau**.

### b) `MarketNewsPage.tsx` — nơi giữ logic thật

State liên quan:

```tsx
const [articles, setArticles] = useState<NewspaperSummary[]>([])
const [deletingUrl, setDeletingUrl] = useState<string | null>(null)
```

Hàm xử lý xoá:

```tsx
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
```

- `window.confirm(...)`: hỏi xác nhận; người dùng bấm Cancel → `return`, không làm gì.
- `setDeletingUrl(url)`: đánh dấu **đang xoá bài nào** → React vẽ lại, chỉ thẻ có URL khớp bị khoá nút.
- `await deleteNewspaperSummaryByUrl(url)`: gọi API xoá thật.
- `setArticles(prev => prev.filter(...))`: xoá thẻ khỏi state → biến mất khỏi lưới **không cần gọi lại API**.
- `catch`: API lỗi → hiện `alert` báo thất bại.
- `finally`: luôn `setDeletingUrl(null)` để mở khoá nút dù thành công hay lỗi.

Truyền prop xuống mỗi thẻ:

```tsx
{articles.map((article) => (
  <NewsCard
    key={article.newspaper_url}
    article={article}
    onDelete={handleDelete}
    isDeleting={deletingUrl === article.newspaper_url}
  />
))}
```

Vì `isDeleting` so sánh với **URL cụ thể**, chỉ **một thẻ** bị khoá nút tại một thời điểm; các thẻ khác vẫn bấm Xoá được bình thường.

### c) `api/marketNews.ts` — lớp API client

```ts
export async function deleteNewspaperSummaryByUrl(url: string): Promise<void> {
  const params = new URLSearchParams({ url })
  const res = await fetch(`${API_BASE}/newspaper-summaries?${params.toString()}`, {
    method: 'DELETE',
  })
  if (!res.ok) {
    throw new Error(`Xoá newspaper-summaries thất bại (${res.status})`)
  }
}
```

- `newspaper_url` được đưa lên **query string** (`?url=...`) và để `URLSearchParams` tự encode (URL có thể chứa ký tự đặc biệt).
- Backend trả **204 No Content** → không có body, nên hàm trả `Promise<void>` và không gọi `res.json()`.
- `if (!res.ok) throw` → để `handleDelete` bắt được ở `catch`.

> Vì sao `deleteNewspaperSummaryByUrl` là **hàm async** mà vẫn gọi được `await`? Hàm `async` luôn trả về `Promise`, nên `await` "chờ" tới khi promise hoàn tất (thành công hoặc throw). Khi throw, `await` sẽ ném lỗi vào khối `catch`.

### d) Backend — endpoint `DELETE /newspaper-summaries`

Dữ liệu đi tuần tự router → service → repository:

- Router ([router.py](../../../backend/modules/market_news/router.py#L61-L71)): khai báo `DELETE /newspaper-summaries`, `status_code=204`, nhận `url` bắt buộc qua `Query(...)`, gọi `service.delete_by_url(url)`.
- Service ([service.py](../../../backend/modules/market_news/service.py#L29-L33)): `delete_by_url()` gọi repository rồi `await self._repository.commit()` để chốt transaction, trả về số bản ghi đã xoá.
- Repository ([repository.py](../../../backend/modules/market_news/repository.py#L95-L101)): dựng `delete(NewspaperTopicTagging).where(newspaper_url == url)`, thực thi và trả `result.rowcount` (số dòng bị xoá).

> Endpoint mang tính **idempotent**: gọi xoá một URL không tồn tại vẫn trả `204` (rowcount = 0), không báo lỗi.

## 4. Hợp đồng API

**`DELETE /api/market-news/newspaper-summaries`**

| Query | Bắt buộc | Mô tả |
|---|---|---|
| `url` | Có | `newspaper_url` của bài cần xoá |

- **Response:** `204 No Content` (không body) khi thành công.
- Thiếu `url` → `422` (FastAPI validate query bắt buộc).
- Xoá URL không tồn tại vẫn `204` (idempotent).

Kiểm tra nhanh bằng curl:

```bash
curl -X DELETE "http://localhost:8000/api/market-news/newspaper-summaries?url=https://example.com/bai-bao" -i
```

## 5. Ghép nối ở môi trường dev và prod

- **Dev:** Vite (`3001`) gọi `/api/...` tương đối; `vite.config.ts` proxy `/api` → `http://localhost:8000`.
- **Prod:** FastAPI phục vụ cả static lẫn API **cùng origin** nên không cần proxy/CORS.

## 6. Điểm cần lưu ý

- **Chỉ khoá đúng một nút:** nhờ so sánh `deletingUrl === article.newspaper_url`; không có `deletingUrl` thì dùng `useState` để đảm bảo React re-render mỗi khi đổi trạng thái.
- **Xác nhận bằng `window.confirm`:** cách xác nhận "thô" của trình duyệt; nếu muốn UI đẹp hơn nên thay bằng modal tự viết (sửa sau).
- **Không cần refetch:** sau khi xoá, state `articles` được `filter` cục bộ nên lưới cập nhật ngay, không gọi lại API danh sách.
- **Lỗi hiển thị bằng `window.alert`:** chưa có thông báo lỗi "đẹp" / toast; API lỗi sẽ bật alert.
- **Khác `get_news.MD`:** luồng đọc (GET) nằm ở tài liệu [get_news.MD](./get_news.MD); tài liệu này chỉ mô tả luồng xoá.
