# Navbar — Cơ chế hoạt động

Tài liệu này giải thích cách Navbar trong dự án Finance Web hoạt động: nó nằm ở đâu trong cây component, dùng công nghệ gì, và cách để chỉnh sửa / thêm mục mới.

## 1. Navbar nằm ở đâu trong cây component

Luồng render từ ngoài vào trong:

```
main.tsx
└── <StrictMode>
    └── <BrowserRouter>          ← cung cấp "ngữ cảnh" routing cho toàn app
        └── <App />              ← khai báo danh sách route
            └── <Routes>
                └── <Route element={<MainLayout />}>
                    ├── <Navbar />      ← hiển thị ở đây (1 lần duy nhất)
                    └── <Outlet />      ← nơi page hiện tại được render vào
                        ├── /tin-tuc   → MarketNewsPage
                        └── /chatbot   → ChatbotPage
```

Điểm quan trọng: **Navbar chỉ được khai báo một lần duy nhất**, đặt trong `MainLayout`. Các page (`MarketNewsPage`, `ChatbotPage`) **không đụng tới Navbar**. Nhờ vậy khi bạn thêm trang mới, Navbar tự động xuất hiện mà không phải copy code.

### Vai trò từng file

| File | Vai trò |
|---|---|
| `frontend/src/main.tsx` | Bọc `<BrowserRouter>` quanh `<App />` để kích hoạt routing |
| `frontend/src/App.tsx` | Khai báo `<Routes>` và danh sách đường dẫn (route) |
| `frontend/src/components/layout/MainLayout.tsx` | Khung chung: render `<Navbar />` + `<Outlet />` |
| `frontend/src/components/layout/Navbar.tsx` | Thanh điều hướng, chứa các link |
| `frontend/src/pages/*.tsx` | Nội dung của từng trang |

## 2. Navbar hoạt động như thế nào

### a) Dữ liệu cấu hình — `NAV_ITEMS`

Navbar không hard-code từng nút, mà đọc từ một mảng cấu hình:

```ts
const NAV_ITEMS = [
  { to: '/chatbot', label: 'Chatbot tài chính' },
  { to: '/tin-tuc', label: 'Tin tức thị trường' },
]
```

- `to`: đường dẫn đích (khớp với `path` khai báo trong `App.tsx`).
- `label`: chữ hiển thị cho người dùng.
- Thứ tự trong mảng = thứ tự hiển thị từ trái sang phải.

Navbar dùng `.map()` để render mỗi phần tử thành một link. Muốn đổi thứ tự (ví dụ đưa Chatbot sang trái), chỉ cần đổi thứ tự trong mảng này — không cần sửa JSX.

### b) `NavLink` — link "biết" mình đang active

Navbar dùng `<NavLink>` của React Router (thay vì `<Link>` hay `<a>`).

- `<a href>`: sẽ khiến trình duyệt **load lại toàn bộ trang** (mất state, chậm).
- `<Link>`: điều hướng phía client, **không reload trang**, nhưng không tự biết mục nào đang mở.
- `<NavLink>`: giống `<Link>`, nhưng **tự biết** route hiện tại có khớp với `to` không, và truyền cờ `isActive` cho bạn.

Navbar tận dụng `isActive` để tự đổi màu mục đang được chọn:

```tsx
<NavLink
  to={item.to}
  className={({ isActive }) =>
    `text-sm font-medium transition-colors ${
      isActive
        ? 'text-violet-600 dark:text-violet-400'          // đang active: màu tím
        : 'text-slate-600 hover:text-slate-900 ...'        // bình thường
    }`
  }
>
  {item.label}
</NavLink>
```

Đây là lý do Navbar **không cần `useState`** để theo dõi "đang ở tab nào" — React Router lo việc đó. Khi URL đổi, `NavLink` tự tính lại `isActive` và re-render.

### c) Luồng khi người dùng bấm một mục

1. Người dùng bấm "Tin tức thị trường".
2. `NavLink` yêu cầu Router đổi URL sang `/tin-tuc` (không reload trình duyệt).
3. `BrowserRouter` phát hiện URL thay đổi.
4. `<Routes>` khớp `/tin-tuc` với `<MarketNewsPage />`.
5. `MainLayout` giữ nguyên `<Navbar />` (không render lại từ đầu), chỉ thay nội dung bên trong `<Outlet />` bằng `MarketNewsPage`.
6. `NavLink` cập nhật lại màu: mục `tin-tuc` thành active, mục `chatbot` trở về bình thường.

### d) Route mặc định

Trong `App.tsx`:

```tsx
<Route index element={<Navigate to="/tin-tuc" replace />} />
```

Khi vào `/` (root), app tự chuyển hướng sang `/tin-tuc`. `replace` nghĩa là thay thế lịch sử, để bấm nút Back không bị quay lại `/` rồi lại bị đẩy đi.

## 3. Styling bằng Tailwind CSS

Navbar không có file CSS riêng; toàn bộ style viết trực tiếp bằng class Tailwind trong JSX:

| Class | Ý nghĩa |
|---|---|
| `flex h-14 items-center gap-6` | Bố cục ngang, cao 56px, canh giữa theo chiều dọc, khoảng cách 24px giữa các mục |
| `border-b border-slate-200` | Đường viền dưới |
| `bg-white dark:bg-slate-900` | Nền sáng (light mode) / tối (dark mode) |
| `px-6` | Padding hai bên 24px |
| `text-sm font-medium` | Cỡ chữ nhỏ, đậm vừa |
| `transition-colors` | Hiệu ứng chuyển màu mượt khi hover/active |

Vì dùng Tailwind, muốn chỉnh giao diện thì sửa thẳng `className` trong `Navbar.tsx`, không cần tìm file CSS.

## 4. Cách thêm một mục mới vào Navbar

Giả sử muốn thêm trang "Danh mục đầu tư" (`/danh-muc`):

1. Tạo page: `frontend/src/pages/PortfolioPage.tsx`.
2. Khai báo route trong `App.tsx`:
   ```tsx
   <Route path="/danh-muc" element={<PortfolioPage />} />
   ```
3. Thêm một dòng vào `NAV_ITEMS` trong `Navbar.tsx`:
   ```ts
   { to: '/danh-muc', label: 'Danh mục đầu tư' },
   ```

Xong — Navbar tự hiển thị mục mới, đúng vị trí theo thứ tự trong mảng.

## 5. Lưu ý khi triển khai

- **SPA fallback**: khi chạy qua Vite dev server, mọi route đều hoạt động. Nhưng khi build ra `backend/static` và phục vụ bằng **FastAPI**, nếu người dùng gõ trực tiếp `/chatbot` rồi F5, server sẽ trả 404 vì không có file vật lý tại đường dẫn đó. Backend cần cấu hình trả về `index.html` cho mọi route không khớp file tĩnh.
- **Khung `#root`**: `index.css` hiện đặt `#root { width: 1126px; margin: 0 auto; border-inline: ... }`, nên Navbar bị bó trong khung 1126px giữa màn hình. Muốn Navbar tràn full chiều ngang thì cần chỉnh lại style `#root`.
