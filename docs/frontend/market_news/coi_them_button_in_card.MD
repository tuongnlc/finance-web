# Nút "Coi thêm" trong thẻ tin — Cơ chế hoạt động

Tài liệu này giải thích nút **Coi thêm** trên mỗi thẻ tin ở trang **Tin tức thị trường** (`/tin-tuc`): mặc định UI chỉ hiện tiêu đề và các thông tin phụ (ngày, cổ phiếu, quỹ, loại phân tích); khi bấm **Coi thêm** mới xổ ra phần tóm tắt (`newspaper_summary`).

## 1. Tổng quan luồng hoạt động

```
Người dùng xem <NewsCard>
        │
        ├─ isExpanded = false  →  ẩn summary, nút hiện chữ "Coi thêm"
        │
Người dùng bấm nút "Coi thêm"
        │
        ▼
NewsCard.tsx   ← setIsExpanded((v) => !v)   (đảo trạng thái, state cục bộ trong card)
        │
        ▼
React re-render thẻ đó
        │
        ├─ isExpanded = true  →  render <p> summary + nút đổi thành "Thu gọn"
        │
Người dùng bấm "Thu gọn"  →  setIsExpanded(false)  →  summary biến mất
```

Điểm quan trọng: đây là **state cục bộ** nằm ngay trong `NewsCard`. Không có API, không cần component cha, và **mỗi thẻ tự quản lý trạng thái mở/đóng của riêng nó** — mở thẻ này không ảnh hưởng thẻ khác.

## 2. Các file liên quan

| File | Vai trò |
|---|---|
| `frontend/src/components/market_news/NewsCard.tsx` | Chứa state `isExpanded`, nút "Coi thêm"/"Thu gọn" và phần render có điều kiện của summary |
| `frontend/src/types/market_news/news.ts` | Định nghĩa type `NewspaperSummary` (gồm `newspaper_summary`) mà card nhận qua prop |

## 3. Chi tiết từng bước

### a) State mở/đóng ([NewsCard.tsx](../../../frontend/src/components/market_news/NewsCard.tsx#L1-L12))

```tsx
import { useState } from 'react'

function NewsCard({ article, onDelete, isDeleting = false }: NewsCardProps) {
  const [isExpanded, setIsExpanded] = useState(false)
  ...
}
```

- `useState(false)`: mặc định **đóng** — summary chưa hiện.
- `isExpanded`: trạng thái hiện tại (đang mở hay đóng).
- `setIsExpanded`: hàm đổi trạng thái, gọi xong React tự vẽ lại component.
- Vì state nằm trong `NewsCard`, mỗi card có một `isExpanded` riêng.

### b) Nút "Coi thêm" ([NewsCard.tsx](../../../frontend/src/components/market_news/NewsCard.tsx#L39-L48))

```tsx
{article.newspaper_summary && (
  <button
    type="button"
    onClick={() => setIsExpanded((v) => !v)}
    aria-expanded={isExpanded}
    className="mt-10 rounded-md px-3 py-1 text-sm font-medium text-white transition-colors hover:bg-violet-600"
  >
    {isExpanded ? 'Thu gọn' : 'Coi thêm'}
  </button>
)}
```

- `{article.newspaper_summary && (...)}`: chỉ render nút khi bài **có** tóm tắt. Nếu `newspaper_summary` rỗng/null thì không hiện nút (tránh bấm mà không có gì để xem).
- `onClick={() => setIsExpanded((v) => !v)}`: đảo trạng thái. Dùng **functional update** `(v) => !v` để luôn tính trên giá trị mới nhất, an toàn khi cập nhật nhanh.
- `{isExpanded ? 'Thu gọn' : 'Coi thêm'}`: đổi nhãn theo trạng thái — đang mở thì báo "Thu gọn".
- `type="button"`: tránh vô tình submit form.
- `aria-expanded={isExpanded}`: cho trình đọc màn hình biết vùng nội dung đang mở hay đóng.

> **Về style:** nút dùng nền trong suốt + chữ trắng (`text-white`). Vì nền card màu trắng nên mặc định nút gần như "ẩn"; khi rê chuột vào, `hover:bg-violet-600` đổ nền tím và `transition-colors` giúp chuyển màu mượt.

### c) Chỉ render summary khi đã mở ([NewsCard.tsx](../../../frontend/src/components/market_news/NewsCard.tsx#L49-L53))

```tsx
{isExpanded && (
  <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
    {article.newspaper_summary}
  </p>
)}
```

- `{isExpanded && (...)}`: chỉ render `<p>` khi `isExpanded === true`. Đây là kỹ thuật **conditional rendering** cơ bản của React.
- Khi `isExpanded` đổi giá trị, React re-render và thêm/bỏ đoạn `<p>` này khỏi DOM.

## 4. Vì sao dùng state mà không cần API

- Summary đã có sẵn trong prop `article` (fetch từ trước ở trang danh sách). Nút chỉ **giấu/hiện** dữ liệu đã có, nên không cần gọi lại mạng.
- Toàn bộ hành vi là "thuần giao diện" → đặt state ngay trong component là đủ, không cần "lifted state" lên `MarketNewsPage`.

## 5. Điểm cần lưu ý

- **Mặc định ẩn:** UI ban đầu chỉ hiện tiêu đề + ngày + cổ phiếu + quỹ + loại phân tích; summary chỉ xuất hiện sau khi bấm.
- **Từng thẻ độc lập:** `isExpanded` là state riêng mỗi card nên mở/đóng không ảnh hưởng lẫn nhau.
- **Chỉ hiện nút khi có summary:** nhờ điều kiện `article.newspaper_summary &&`, tránh nút "rỗng".
- **Màu nút:** hiện chữ trắng trên nền trong suốt nên chỉ rõ khi hover. Nếu muốn nút luôn dễ thấy, có thể đổi sang nền/viền màu (ví dụ tông tím `violet` cho đồng bộ navbar).
- **Tương phản màu:** chữ trắng trên nền trắng kém tương phản — cân nhắc khi làm accessibility.
- **Class `text-s` không hợp lệ:** các dòng thông tin phụ trong card đang dùng `text-s` (không phải class Tailwind hợp lệ, đúng ra là `text-xs`/`text-sm`), nên kích cỡ chữ không như mong muốn.
- **Liên quan:** luồng đọc dữ liệu ở [get_news.MD](./get_news.MD); nút xoá ở [delete_button.MD](./delete_button.MD).
