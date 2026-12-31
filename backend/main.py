# --- diagnostics bootstrap: install crash/exception logging before app code ---
import os as _diag_os
import sys as _diag_sys

_diag_dir = _diag_os.path.dirname(_diag_os.path.abspath(__file__))
if _diag_dir not in _diag_sys.path:
    _diag_sys.path.insert(0, _diag_dir)



import asyncio
import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from security import SecurityMiddleware
from shared.infrastructure.lakebase.engine import (
    dispose_engine,
    start_token_refresh,
    stop_token_refresh,
    warm_up,
)
from modules.ai_chatbot.router.conversation import (
    router as ai_chatbot_conversation_router,
)
from modules.ai_chatbot.router.message import router as ai_chatbot_message_router
from modules.ai_chatbot.router.session import router as ai_chatbot_router
from modules.llm.chat_agent.warm_up import warm_up_llm
from modules.llm.router.chat import router as llm_chat_router
from modules.market_news.router import router as market_news_router

# --- Logging Setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Warm-up kết nối/token một lần lúc boot để request đầu của user không chờ.

    Token Lakebase được lấy ngay khi start và tự làm mới ở thread nền, không phụ
    thuộc vào việc user gửi tin nhắn. Tầng LLM (graph + authen MLflow + prompt)
    cũng được warm sẵn; chạy trong thread riêng vì là lời gọi blocking.
    """
    await warm_up()
    await asyncio.to_thread(warm_up_llm)
    start_token_refresh()
    try:
        yield
    finally:
        stop_token_refresh()
        await dispose_engine()


# Swagger UI (/docs) and ReDoc (/redoc) are enabled; the CSP allows their CDN + inline scripts
app = FastAPI(title="Simple FastAPI + React App", lifespan=lifespan)
app.add_middleware(SecurityMiddleware)


# --- Feature modules (routers) ---
app.include_router(market_news_router)
app.include_router(ai_chatbot_router)
app.include_router(ai_chatbot_conversation_router)
app.include_router(ai_chatbot_message_router)
app.include_router(llm_chat_router)

# --- Static Files Setup ---
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(static_dir, exist_ok=True)

app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

# --- Catch-all for React Routes ---
@app.get("/{full_path:path}")
async def serve_react(full_path: str):
    index_html = os.path.join(static_dir, "index.html")
    if os.path.exists(index_html):
        logger.info(f"Serving React frontend for path: /{full_path}")
        return FileResponse(index_html)
    logger.error("Frontend not built. index.html missing.")
    raise HTTPException(
        status_code=404,
        detail="Frontend not built. Please run 'npm run build' first."
    )