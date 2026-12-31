"""Warm-up tầng LLM/MLflow khi app khởi động.

Dời chi phí "cold path" của request đầu tiên (dựng graph, authen MLflow, tải
prompt từ Prompt Registry) sang lúc boot. Lỗi được nuốt để app vẫn khởi động
được khi MLflow tạm thời chưa sẵn sàng; request sau sẽ tự thử lại.
"""

from __future__ import annotations

import logging

from modules.llm.chat_agent.call_mcp_server import _get_workspace_client
from modules.llm.chat_agent.graph_v2 import build_graph

# Dùng đúng helper ``lru_cache`` mà node query_understand gọi khi chạy thật, để
# warm đúng cache của node (khởi tạo client + authen MLflow + tải prompt).
from modules.llm.chat_agent.node.query_understand_node import _load_query_understand_prompt_template

# Tương tự: warm cache prompt final_answer mà node generate_answer dùng.
from modules.llm.chat_agent.node.generate_answer_node import (
    _load_final_answer_prompt_template,
)

logger = logging.getLogger(__name__)

__all__ = ["warm_up_llm"]


def warm_up_llm() -> None:
    """Kích hoạt sẵn các kết nối/đối tượng dùng chung của tầng LLM.

    Làm sẵn ngay lúc app boot để:
    - dựng + compile graph (cache qua ``lru_cache``);
    - khởi tạo ``QueryUnderstandClient`` (đặt tracking/registry URI của MLflow);
    - authen MLflow và tải prompt version từ Prompt Registry (điền cache) cho cả
      prompt query_understand lẫn prompt final_answer;
    - lấy sẵn token OAuth M2M cho MCP server (tránh round-trip ở request đầu).

    Các lời gọi này blocking (mạng) nên tầng gọi chạy trong thread riêng.
    """
    try:
        build_graph()
        _load_query_understand_prompt_template()
        _load_final_answer_prompt_template()
        # Warm token OAuth M2M cho MCP server (lấy token ngay lúc boot thay vì
        # ở request đầu). Đặt cuối để lỗi mạng ở đây không chặn các bước trên.
        _get_workspace_client().config.authenticate()
        logger.info("Warm-up LLM xong (graph + MLflow + prompt sẵn sàng).")
    except Exception:
        logger.exception("Warm-up LLM thất bại; app vẫn khởi động.")
