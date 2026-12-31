"""Runner dùng chung để chạy graph LangGraph cho một câu hỏi.

Tách khỏi tầng Streamlit (``components/chat/*/state.py``) để cả ``floating_chat``
và ``financial_chatbot`` tái sử dụng: chỉ nhận graph + câu hỏi, không đụng tới
``st.session_state``.
"""

from __future__ import annotations

from typing import Any, Callable, Iterator

import mlflow

TRACE_SPAN_NAME = "run_floating_chat_graph"


def stream_graph(
    graph: Any,
    question: str,
    chat_historical: str = "",
) -> Iterator[tuple[str, dict[str, Any]]]:
    """Chạy graph và yield ``(node_name, state)`` sau MỖI node.

    ``state`` là dict tích luỹ tới thời điểm node vừa xong (dùng chung một dict
    và cập nhật dần), phục vụ báo tiến trình realtime cho UI.

    ``chat_historical`` (nếu truyền) là lịch sử hội thoại đã serialize; chỉ được
    node ``generate_answer`` tiêu thụ khi render prompt cuối.
    """
    # Span gốc của trace: mọi span con (graph, node, MCP, LLM) mà autolog sinh
    # ra sẽ tự nest dưới đây vì cùng context.
    with mlflow.start_span(name=TRACE_SPAN_NAME, span_type="CHAIN") as span:
        span.set_inputs({"question": question})
        # Log trace_id / trace_name mà MLflow đang dùng cho câu hỏi này để tra
        # cứu trên MLflow UI.
        print(
            "MLflow trace started: trace_id=%s trace_name=%s span_id=%s"
            % (span.trace_id, span.name, span.span_id)
        )
        # Stream theo từng node (updates) thay vì invoke để báo tiến độ.
        state: dict[str, Any] = {}
        for chunk in graph.stream(
            {"question": question, "chat_historical": chat_historical},
            stream_mode="updates",
        ):
            for node_name, node_output in chunk.items():
                state.update(node_output)
                yield node_name, state
        span.set_outputs(state)
    print(
        "MLflow trace finished: trace_id=%s trace_name=%s"
        % (span.trace_id, span.name)
    )


def run_graph(
    graph: Any,
    question: str,
    on_node: Callable[[str, dict[str, Any]], None] | None = None,
    chat_historical: str = "",
) -> dict[str, Any]:
    """Chạy graph cho ``question`` và trả về state cuối cùng.

    ``on_node`` (nếu truyền) được gọi sau MỖI node với tên node vừa xong và
    state tích luỹ tới thời điểm đó, để tầng UI cập nhật dòng trạng thái
    (ví dụ: phân tích câu hỏi -> tra cứu dữ liệu).

    Graph đã được cache ở tầng gọi nên không dựng lại mỗi tin nhắn.
    """
    state: dict[str, Any] = {}
    for node_name, current_state in stream_graph(graph, question, chat_historical):
        state = current_state
        if on_node is not None:
            on_node(node_name, state)
    return state
