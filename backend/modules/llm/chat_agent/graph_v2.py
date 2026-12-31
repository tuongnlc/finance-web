"""
Graph v2 cho AI Chatbot.

Graph gồm node ``query_understand`` (phân loại câu hỏi) và hàm định tuyến
``route_after_understand``; tùy ``question_type`` mà rẽ sang tool tra cứu
(``business_financial_tool`` / ``business_news_tool``) rồi qua
``generate_answer``, hoặc trả lời ngay.

Luồng:
    Step 1: user input
    Step 2: query_understand -> QueryUnderstandResult
    Step 3.1: nhãn thuộc IMMEDIATE_REPLIES -> END (``answer`` đã có sẵn)
    Step 3.2: business_financial / news -> tool tra cứu -> generate_answer -> END
    Step 3.3: economy_knowledge -> generate_answer -> END
"""

from __future__ import annotations

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from config import get_gcp_key

from modules.llm.chat_agent.node.business_financial_node import (
    call_business_financial,
)
from modules.llm.chat_agent.node.business_news_node import call_business_news
from modules.llm.chat_agent.node.generate_answer_node import generate_answer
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
        # Step 3.1: nhãn thuộc IMMEDIATE_REPLIES -> dừng, ``answer`` đã có sẵn.
        if state.get("answer") is not None:
            return END
        # Step 3.2: số liệu tài chính doanh nghiệp (business_financial) -> gọi
        # tool business_financial.
        if state["result"].question_type == "business_financial":
            return "business_financial_tool"
        # Step 3.2: Thông tin thị trường (news) -> gọi tool business_news.
        if state["result"].question_type == "news":
            return "business_news_tool"

        # Step 3.3: còn lại (economy_knowledge) -> sinh câu trả lời trực tiếp từ
        # kiến thức, không cần tool tra cứu.
        return "generate_answer"

    graph = StateGraph(ChatState)
    graph.add_node("query_understand", query_understand)
    graph.add_node("business_financial_tool", call_business_financial)
    graph.add_node("business_news_tool", call_business_news)
    graph.add_node("generate_answer", generate_answer)
    graph.add_edge(START, "query_understand")
    graph.add_conditional_edges("query_understand", route_after_understand)
    # Step 3.2: sau khi tool lấy context -> generate_answer sinh câu trả lời cuối.
    graph.add_edge("business_financial_tool", "generate_answer")
    graph.add_edge("business_news_tool", "generate_answer")
    graph.add_edge("generate_answer", END)
    return graph.compile()
