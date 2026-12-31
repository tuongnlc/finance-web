"""API endpoint chat: bọc graph v2 (hiện chỉ chạy ``query_understand``)."""

from __future__ import annotations

from fastapi import APIRouter

from modules.llm.chat_agent.graph_v2 import build_graph
from modules.llm.chat_agent.runner import run_graph
from modules.llm.schemas.chat.chat import ChatInput, ChatOutput

router = APIRouter(prefix="/api/llm", tags=["llm-chat"])


@router.post(
    "/chat",
    response_model=ChatOutput,
    summary="Gửi câu hỏi và nhận kết quả query_understand",
)
def chat(payload: ChatInput) -> ChatOutput:
    """Chạy graph cho ``payload.question`` và trả về state cuối.

    Để endpoint ở dạng sync (``def``) vì graph và các node gọi LLM là blocking;
    FastAPI sẽ tự chạy trong threadpool nên không chặn event loop.
    """
    graph = build_graph()
    state = run_graph(graph, payload.question)
    return ChatOutput(answer=state.get("answer"), result=state["result"])
