# Project Setup — finance-web

Tài liệu mô tả cấu trúc code hiện tại, technical stack, yêu cầu của Databricks Apps và các bước deploy.

> Cập nhật lần cuối: 2026-12-28

---

## 1. Tổng quan

`finance-web` là ứng dụng full-stack mẫu chạy trên **Databricks Apps**, gồm:

- **Frontend**: React + TypeScript + Vite (build ra file tĩnh).
- **Backend**: FastAPI (Python) — vừa cung cấp REST API vừa phục vụ file tĩnh của frontend.

Mô hình: FastAPI đóng vai trò "web server" duy nhất. Frontend sau khi build được đặt trong `backend/static/` và được FastAPI phục vụ tại `/`; các API nằm dưới `/api/*`.

---

## 2. Cấu trúc code hiện tại

```
finance-web/
├── app.yaml                  # Cấu hình runtime cho Databricks Apps (command khởi chạy)
├── manifest.yaml             # Metadata của app (version, name, description)
├── package.json              # Node workspace gốc: scripts build/dev + toàn bộ deps frontend
├── package-lock.json         # Lock file npm (dùng để npm install tái lập được)
├── requirements.txt          # Deps Python cho Databricks  ⚠️ HIỆN ĐANG RỖNG
├── README.MD                 # Hướng dẫn gốc của template
├── test.txt                  # (rỗng)
├── .gitignore
│
├── backend/                  # FastAPI backend
│   ├── main.py               # Khởi tạo app, API routes, mount static, catch-all React
│   ├── security.py           # SecurityMiddleware: CSP + kiểm tra Origin/CSRF
│   ├── pyproject.toml        # Deps Python (chỉ phục vụ dev local bằng uv)
│   ├── uv.lock               # Lock file uv
│   ├── README.md             # (rỗng)
│   └── .venv/                # Virtualenv local (không commit)
│
└── frontend/                 # React + Vite frontend
    ├── index.html            # Entry HTML (root div #root)
    ├── vite.config.ts        # Cấu hình Vite; build.outDir trỏ về ../backend/static
    ├── tsconfig.json
    ├── tsconfig.app.json
    ├── tsconfig.node.json
    ├── eslint.config.js
    ├── public/               # Tài nguyên tĩnh: favicon.svg, icons.svg
    └── src/
        ├── main.tsx          # Mount React vào #root
        ├── App.tsx           # Component gốc (UI mẫu)
        ├── App.css, index.css
        └── assets/           # hero.png, react.svg, vite.svg
```

Ghi chú: `backend/static/` là thư mục **được sinh ra bởi bước build** (`npm run build`), không phải code nguồn. FastAPI phục vụ frontend từ thư mục này.

---

## 3. Technical stack

### Frontend
| Thành phần | Phiên bản / Ghi chú |
|---|---|
| React | `^19.3.1` |
| React DOM | `^19.3.1` |
| TypeScript | `~6.0.3` |
| Vite | `^8.4.5` |
| Chart.js / react-chartjs-2 | `4.5.1` / `5.3.1` |
| ESLint | `^10.17.0` |
| Node.js | yêu cầu `>=22.23.4` (khai báo trong `engines`) |

### Backend
| Thành phần | Phiên bản / Ghi chú |
|---|---|
| Python | `>=3.11` (`backend/pyproject.toml`) |
| FastAPI | `0.169.1` |
| Starlette | `1.11.2` |
| Pydantic | `2.x` (phụ thuộc FastAPI) |
| Uvicorn | ASGI server dùng để chạy app (xem mục 7) |

---

## 4. Luồng hoạt động của backend

Nguồn: [backend/main.py](file:///Users/tuongnguyen/Desktop/projects/finance-web/backend/main.py)

1. **Khởi tạo app**: `app = FastAPI(title="Simple FastAPI + React App")`. Hiện tại `/docs` (Swagger UI) và `/redoc` đã được **bật**.
2. **Middleware bảo mật**: `app.add_middleware(SecurityMiddleware)`.
3. **API routes**:
   - `GET /api/hello` → `{"message": "Hello from FastAPI!"}`
   - `GET /api/health` → `{"status": "healthy"}` (dùng được làm health check)
   - `GET /api/data` → dataset mẫu `{x, y}` + metadata cho biểu đồ
4. **Phục vụ static**: `app.mount("/", StaticFiles(directory=backend/static, html=True))` — phục vụ file đã build.
5. **Catch-all React Router**: `GET /{full_path:path}` trả `backend/static/index.html` nếu tồn tại; nếu chưa build thì trả `404` với message *"Frontend not built. Please run 'npm run build' first."*

Thứ tự route: các route `/api/*`, `/docs`, `/openapi.json` được đăng ký trước mount `"/"`, nên chúng luôn thắng khi cùng path.

---

## 5. Security middleware

Nguồn: [backend/security.py](file:///Users/tuongnguyen/Desktop/projects/finance-web/backend/security.py)

Middleware ASGI thêm header bảo mật cho mọi response HTTP:

- `Content-Security-Policy` (kèm `frame-ancestors 'none'`)
- `X-Frame-Options: DENY`
- `X-Content-Type-Options: nosniff`
- `Referrer-Policy`, `Cross-Origin-Opener-Policy`

Ngoài ra, middleware **chặn** các request thay đổi trạng thái (`POST/PUT/PATCH/DELETE`) và WebSocket nếu `Origin` không hợp lệ (kiểm tra theo `DATABRICKS_APP_URL` hoặc `ALLOWED_ORIGINS`).

Lưu ý về CSP: directive `script-src` hiện có thêm `'unsafe-inline'` để trang `/docs` (Swagger UI) render được. Điều này làm giảm mức bảo vệ XSS — nếu đưa lên production, cân nhắc bật có điều kiện theo môi trường.

---

## 6. Build & chạy local

### 6.1. Cài dependencies

```bash
# Python (tạo venv + cài deps backend)
cd /Users/tuongnguyen/Desktop/projects/finance-web/backend
python -m venv .venv && ./.venv/bin/python -m pip install -r ../requirements.txt

# Node (cài deps frontend ở thư mục gốc)
cd /Users/tuongnguyen/Desktop/projects/finance-web
npm install
```

### 6.2. Chế độ dev (nhanh, có hot reload)

Chạy backend và React dev server song song:

```bash
# Terminal 1 — backend
cd /Users/tuongnguyen/Desktop/projects/finance-web/backend
./.venv/bin/uvicorn main:app --reload

# Terminal 2 — frontend dev server
cd /Users/tuongnguyen/Desktop/projects/finance-web
npm run dev
```

- React dev: http://localhost:5173
- Backend API / Swagger: http://localhost:8000/docs

### 6.3. Chế độ production (FastAPI phục vụ React)

```bash
# 1) Build frontend — output đổ vào backend/static
cd /Users/tuongnguyen/Desktop/projects/finance-web
npm run build

# 2) Chạy backend
cd /Users/tuongnguyen/Desktop/projects/finance-web/backend
./.venv/bin/uvicorn main:app
```

Mở http://localhost:8000/ để thấy React, http://localhost:8000/docs cho Swagger.

Cấu hình `build.outDir = '../backend/static'` trong [frontend/vite.config.ts](file:///Users/tuongnguyen/Desktop/projects/finance-web/frontend/vite.config.ts) đảm bảo bước build ghi trực tiếp vào đúng thư mục FastAPI phục vụ.

---

## 7. Yêu cầu của Databricks Apps

### 7.1. Cấu hình runtime — `app.yaml`

File [app.yaml](file:///Users/tuongnguyen/Desktop/projects/finance-web/app.yaml) phải nằm ở **thư mục gốc** dự án và định nghĩa cách app khởi chạy:

```yaml
command: ["uvicorn", "backend.main:app"]
```

Các setting được hỗ trợ: `command`, `env`, `health_check`.

### 7.2. Logic build & deploy của Databricks

Khi deploy, Databricks kiểm tra sự tồn tại của `package.json` ở gốc để quyết định có chạy bước Node hay không. Nếu có `package.json`, trình tự là:

1. Cài Node deps: `npm install` (hoặc `pnpm install --frozen-lockfile` nếu có `pnpm-lock.yaml`).
2. Cài Python deps:
   - Nếu có `requirements.txt` → `pip install -r requirements.txt`
   - Ngược lại, nếu có `pyproject.toml` + `uv.lock` → `uv sync`
3. Chạy script `build` trong `package.json` (tức `npm run build`) — **Databricks tự chạy bước này**.
4. Chạy `command` trong `app.yaml`.

Điểm quan trọng: biến `DATABRICKS_APP_PORT` được **thay thế bằng số cổng thực tế trong `command`** lúc runtime. Databricks không chạy command qua shell, nên các biến môi trường khác không tự có trong command.

### 7.3. Yêu cầu khác

- Workspace Databricks có bật **Databricks Apps**, và bạn có quyền tạo/deploy app.
- Repo (hoặc source) phải chứa đầy đủ: `app.yaml`, file phụ thuộc (`package.json`, `requirements.txt`), và entry point.
- App phải lắng nghe trên đúng cổng mà Databricks cấp.

---

## 8. Các bước deploy

1. **Build kiểm tra trước (khuyến nghị)**: chạy `npm run build` ở local, đảm bảo `backend/static/index.html` được sinh ra và app chạy OK ở `http://localhost:8000/`.
2. **Đảm bảo `requirements.txt` ở gốc có đủ deps** (xem mục 9 — hiện đang rỗng).
3. **Tạo app** trong Databricks (UI: *Compute → Apps → Create app*, chọn custom app / Git repo).
4. **Khai báo source code**:
   - **Source code path**: để **trống**, vì toàn bộ project nằm ở gốc repo (`app.yaml`, `backend/`, `frontend/`, `package.json`, `requirements.txt` đều ở root).
   - Chỉ điền khi code app nằm trong một thư mục con (ví dụ `my-app/`).
5. **Deploy** bằng UI hoặc Databricks CLI. CLI cũng hỗ trợ deploy; xem docs để biết cú pháp chính xác theo phiên bản CLI.
6. **Kiểm tra sau deploy**: mở link app, xem trang *Logs* để debug nếu lỗi (xem mục 9 về hai lỗi tiềm ẩn).

---

## 9. Điểm cần lưu ý / vấn đề tiềm ẩn

Các điểm dưới đây **có thể làm deploy thất bại** dù code chạy tốt ở local:

1. **`requirements.txt` đang rỗng (0 byte)** — Đây là file Databricks dùng để `pip install`. Vì file tồn tại (dù rỗng) và nằm ở gốc, Databricks chạy `pip install -r requirements.txt` và **không cài gì cả**, trong khi `pyproject.toml`/`uv.lock` lại nằm trong `backend/` (không được đọc). Kết quả: thiếu `fastapi`, `uvicorn`... → app crash khi start.
   → **Cần điền deps vào `requirements.txt` ở gốc**, tối thiểu: `fastapi`, `uvicorn[standard]`, `starlette`.

2. **`command` trong `app.yaml` chưa bind cổng động** — `["uvicorn", "backend.main:app"]` sẽ dùng cổng mặc định 8000. Nếu Databricks cấp cổng khác, app sẽ không truy cập được. Nên bind đúng cổng mà Databricks cấp, ví dụ dùng `DATABRICKS_APP_PORT` trong command.

3. **Frontend phải được build** — Nếu vì lý do nào đó bước build không sinh ra `backend/static/index.html`, route `/` sẽ trả 404 với message *"Frontend not built..."*.

4. **CSP và `/docs`** — Trang Swagger cần `'unsafe-inline'` trong `script-src`. Nếu siết CSP cho production, `/docs` sẽ trắng trang (đây là lý do bản gốc từng tắt `/docs`).

5. **Health check (khuyến nghị)** — Thêm vào `app.yaml` để Databricks chờ app sẵn sàng:
   ```yaml
   health_check:
     path: '/api/health'
     timeout_seconds: 60
   ```

---

## 10. Biến môi trường liên quan

| Biến | Dùng ở đâu | Ý nghĩa |
|---|---|---|
| `DATABRICKS_APP_URL` | `backend/security.py` | URL của app; dùng để kiểm tra `Origin` hợp lệ |
| `ALLOWED_ORIGINS` | `backend/security.py` | Danh sách origin cho phép thêm (phân tách bằng dấu phẩy) |
| `DATABRICKS_APP_PORT` | `app.yaml` (command) | Cổng Databricks cấp; được thay thế vào command lúc runtime |
