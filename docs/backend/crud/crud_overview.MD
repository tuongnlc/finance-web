# CRUD Overview — module `market_news`

Tài liệu ngắn mô tả cách tổ chức code CRUD nhiều tầng cho domain **newspaper summary**.
Áp dụng cho module `market_news`. Mục tiêu: HTTP, nghiệp vụ, và DB tách bạch rõ ràng.

> Cập nhật lần cuối: 2026-12-29

***

## 1. Kiến trúc tầng

Một request đi một chiều qua các tầng:

```
Client
  │  (HTTP, JSON)
  ▼
Router        ── DTO (request/response) + validate
  │
  ▼
Service       ── nghiệp vụ (business logic), làm việc với domain object
  │
  ▼
Repository    ── truy vấn DB (ORM), map ORM -> domain
  │
  ▼
AsyncSession  ── shared/infrastructure/lakebase (engine + session)
  │
  ▼
Lakebase Postgres
```

Ba loại object song song, mỗi loại thuộc một tầng:

| Object | Vai trò | Tầng | File |
|---|---|---|---|
| `CreateNewspaperSummaryRequest` / `NewspaperSummaryResponse` | DTO — hợp đồng dữ liệu API | API | `schemas.py` |
| `NewspaperSummary` | domain object — thực thể nghiệp vụ | Domain | `domain.py` |
| `NewspaperTopicTagging` | ORM — map bảng DB | Data | `models.py` |

> ORM **không** lọt lên service/router: repository map ORM → domain trước khi trả về.

***

## 2. Các file trong module

```
backend/modules/market_news/
├── router.py        # API endpoints (HTTP)
├── dependencies.py  # nối session -> repository -> service (DI)
├── service.py       # business logic
├── repository.py    # data access + map ORM -> domain
├── domain.py        # domain entity (dataclass, thuần Python)
├── models.py        # ORM model (SQLAlchemy)
└── schemas.py       # DTO (Pydantic)
```

| File | Trách nhiệm | Không được làm |
|---|---|---|
| [router.py](../../../backend/modules/market_news/router.py) | Khai báo endpoint, validate input, gọi service, trả response | Không query DB, không chứa nghiệp vụ |
| [dependencies.py](../../../backend/modules/market_news/dependencies.py) | Cấp repository/service qua `Depends` | Không chứa logic |
| [service.py](../../../backend/modules/market_news/service.py) | Nghiệp vụ, điều phối repository | Không biết HTTP, không import ORM |
| [repository.py](../../../backend/modules/market_news/repository.py) | Truy vấn DB, map ORM → domain | Không chứa nghiệp vụ |
| [domain.py](../../../backend/modules/market_news/domain.py) | Thực thể nghiệp vụ | Không phụ thuộc DB/HTTP |
| [models.py](../../../backend/modules/market_news/models.py) | Map bảng ↔ object | Không chứa nghiệp vụ |
| [schemas.py](../../../backend/modules/market_news/schemas.py) | Validate input, serialize output | Không chứa nghiệp vụ |

Router được đăng ký vào app tại [main.py](../../../backend/main.py) bằng `app.include_router(market_news_router)` — đặt **trước** static mount để không bị route catch-all nuốt.

***

## 3. Bảng dữ liệu

Bảng: `market_news.newspaper_topic_tagging`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `newspaper_url` | text | **Khóa chính** |
| `newspaper_title` | text | |
| `publish_date` | date | có index |
| `newspaper_content` | text | |
| `stocks_mention` | jsonb | `list[str]` |
| `main_topic` | jsonb | `list[str]` |
| `person_mention` | jsonb | `list[str]` |
| `funds_mention` | jsonb | `list[str]` |
| `stock_analysis_type` | text | |
| `newspaper_summary` | text | |
| `sentiment_analysis` | text | |

> Vì `newspaper_url` là khóa chính nên mỗi URL chỉ có **tối đa một** bản ghi.

***

## 4. API hiện có

### `GET /api/market-news/newspaper-summaries`

Lọc newspaper summary theo URL.

**Query params**

| Tên | Bắt buộc | Mô tả |
|---|---|---|
| `url` | ✅ | `newspaper_url` cần lọc |

**Ví dụ**

```bash
curl "http://localhost:8000/api/market-news/newspaper-summaries?url=https://example.com/bai-bao.html"
```

**Response 200**

```json
[
  {
    "newspaper_url": "https://example.com/bai-bao.html",
    "newspaper_title": "Tiêu đề bài báo",
    "publish_date": "2026-01-15",
    "newspaper_content": "...",
    "stocks_mention": ["ABB", "VCB"],
    "main_topic": ["tài chính doanh nghiệp"],
    "person_mention": null,
    "funds_mention": null,
    "stock_analysis_type": "phân tích cơ bản",
    "newspaper_summary": "...",
    "sentiment_analysis": "tích cực"
  }
]
```

Trả về `[]` nếu không có bản ghi nào khớp.

***

## 5. Luồng một request (list_by_url)

```
GET /api/market-news/newspaper-summaries?url=...
   │
   ▼
router.list_newspaper_summaries_by_url      (router.py)
   │  Depends(get_newspaper_summary_service)
   ▼
dependencies: get_session -> get_repository -> get_service   (dependencies.py)
   │
   ▼
service.list_by_url(url)                     (service.py)   -> trả list[NewspaperSummary]
   │
   ▼
repository.list_by_url(url)                  (repository.py)
   │  select(...).where(newspaper_url == url)
   │  map ORM -> domain (_to_domain)
   ▼
Response: response_model=list[NewspaperSummaryResponse]  (domain -> DTO tự động)
```

***

## 6. Thêm một endpoint CRUD mới (checklist)

Ví dụ thêm `create`:

1. **schemas.py** — đã có `CreateNewspaperSummaryRequest` (request body). Thêm response nếu cần.
2. **domain.py** — dùng `NewspaperSummary` hiện có (hoặc thêm field nếu nghiệp vụ cần).
3. **repository.py** — thêm method:
   ```python
   async def create(self, data: NewspaperSummary) -> NewspaperSummary:
       row = NewspaperTopicTagging(**vars(data))
       self._session.add(row)
       await self._session.flush()
       return _to_domain(row)
   ```
4. **service.py** — thêm method gọi repository, đặt nghiệp vụ ở đây:
   ```python
   async def create(self, data: NewspaperSummary) -> NewspaperSummary:
       return await self._repository.create(data)
   ```
5. **router.py** — thêm endpoint, inject service qua `Depends`:
   ```python
   @router.post("/newspaper-summaries", response_model=NewspaperSummaryResponse, status_code=201)
   async def create_newspaper_summary(
       payload: CreateNewspaperSummaryRequest,
       service: NewspaperSummaryService = Depends(get_newspaper_summary_service),
   ):
       domain = NewspaperSummary(**payload.model_dump())
       return await service.create(domain)
   ```
6. **Commit**: repository chỉ `flush`; **commit ở service** (ranh giới transaction) nếu cần.

***

## 7. Ghi chú

- Mọi route dùng DB **phải** khai báo `async def` (dependency `get_session` là async).
- Route mới trong module này tự thêm prefix `/api/market-news` (khai báo ở `APIRouter`).
- Xem thêm: [kết nối Lakebase](../connect_to_lakebase/connect_to_lakebase.MD).
