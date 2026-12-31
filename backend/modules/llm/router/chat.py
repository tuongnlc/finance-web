"""API endpoint chat: stream tiến trình từng bước của graph rồi trả câu trả lời cuối.

Response là NDJSON — mỗi dòng là một event JSON:
- ``{"type": "status", "step": <node>, "message": <text>}`` sau mỗi node xong.
- ``{"type": "final", "answer": <str>}`` khi graph chạy xong.
- ``{"type": "error", "message": <text>}`` nếu có lỗi giữa chừng.
"""

from __future__ import annotations

import json
import logging
from typing import Iterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from modules.llm.chat_agent.graph_v2 import build_graph
from modules.llm.chat_agent.runner import stream_graph
from modules.llm.schemas.chat.chat import ChatInput

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/llm", tags=["llm-chat"])

# Text trạng thái hiển thị cho từng node của graph.
NODE_STATUS_MESSAGES = {
    "query_understand": "Đang phân tích câu hỏi...",
    "business_financial_tool": "Đang tra cứu dữ liệu...",
    "business_news_tool": "Đang tra cứu dữ liệu...",
    "generate_answer": "Đang tổng hợp câu trả lời...",
}


def _to_ndjson(event: dict) -> str:
    # ``ensure_ascii=False`` để giữ nguyên tiếng Việt trong message/answer.
    return json.dumps(event, ensure_ascii=False) + "\n"


def _describe_exception(exc: BaseException) -> str:
    """Mô tả lỗi, bung ``ExceptionGroup`` để lộ lỗi gốc.

    anyio/MCP SDK gói lỗi trong ``ExceptionGroup`` (message kiểu
    "unhandled errors in a TaskGroup"), che mất nguyên nhân thật. Đệ quy vào
    ``.exceptions`` để trả về cả chuỗi lỗi lá, ví dụ:
    ``ExceptionGroup: ... -> [HTTPStatusError: 401 Unauthorized]``.
    """
    if isinstance(exc, BaseExceptionGroup):
        inner = "; ".join(_describe_exception(e) for e in exc.exceptions)
        return f"{type(exc).__name__}: {exc.message} -> [{inner}]"
    return f"{type(exc).__name__}: {exc}"


def _event_stream(question: str) -> Iterator[str]:
    """Chạy graph và phát event sau mỗi node, kết thúc bằng event ``final``."""
    try:
        graph = build_graph()
        state: dict = {}
        for node_name, current_state in stream_graph(graph, question):
            state = current_state
            message = NODE_STATUS_MESSAGES.get(node_name)
            if message is not None:
                yield _to_ndjson(
                    {"type": "status", "step": node_name, "message": message}
                )
        yield _to_ndjson({"type": "final", "answer": state.get("answer") or ""})
    except Exception as exc:
        # Log full traceback (đã gồm cả sub-exception của ExceptionGroup) để
        # thấy nguyên nhân thật trong log server.
        logger.exception("Chat stream thất bại cho câu hỏi: %r", question)
        # Trả thẳng lỗi thật cho client thay vì thông báo chung chung, để không
        # che mất nguyên nhân (vd MLflow MissingSchema, PERMISSION_DENIED, MCP...).
        yield _to_ndjson({"type": "error", "message": _describe_exception(exc)})


@router.post(
    "/chat",
    summary="Gửi câu hỏi và stream tiến trình + câu trả lời cuối của chat agent",
)
def chat(payload: ChatInput) -> StreamingResponse:
    """Chạy graph cho ``payload.question`` và stream tiến trình từng bước.

    Để endpoint ở dạng sync (``def``) vì graph và các node gọi LLM là blocking;
    FastAPI sẽ chạy generator trong threadpool nên không chặn event loop.
    """
    return StreamingResponse(
        _event_stream(payload.question),
        media_type="application/x-ndjson",
    )
