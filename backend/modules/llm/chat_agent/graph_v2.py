"""
Graph v2 cho AI Chatbot (đang dựng dần).

Hiện tại graph chỉ gồm node ``query_understand`` và hàm định tuyến
``route_after_understand``; sau bước này graph kết thúc (END). Các node xử lý
tiếp (business_financial / business_news / generate_answer) sẽ được bổ sung sau.

Luồng:
    Step 1: user input
    Step 2: query_understand -> QueryUnderstandResult
    Step 3: route_after_understand -> END
"""

from __future__ import annotations

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from config import get_gcp_key

from modules.llm.chat_agent.node.query_understand_node import query_understand
from modules.llm.chat_agent.state import ChatState

# Nạp sẵn (warm) cache GCP key ngay khi import graph: lần gọi LLM đầu tiên
# không phải đọc lại secrets.
get_gcp_key()


@lru_cache(maxsize=1)
def build_graph():
    """Tạo graph v2.

    Cache lại bằng ``lru_cache`` để không dựng lại graph mỗi tin nhắn.
    """
    def route_after_understand(state: ChatState) -> str:
        # Hiện chỉ chạy query_understand rồi kết thúc; các nhánh rẽ tiếp theo
        # (business_financial / business_news) sẽ bổ sung khi thêm tool.
        return END

    graph = StateGraph(ChatState)
    graph.add_node("query_understand", query_understand)
    graph.add_edge(START, "query_understand")
    graph.add_conditional_edges("query_understand", route_after_understand)
    return graph.compile()
