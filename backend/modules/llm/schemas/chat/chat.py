"""Schema input/output cho endpoint chat (bọc graph)."""

from __future__ import annotations

from pydantic import BaseModel

from ..query_understand import QueryUnderstandResult


class ChatInput(BaseModel):
    """Payload user gửi lên."""

    question: str


class ChatOutput(BaseModel):
    """Payload trả về.

    Tạm thời dùng thẳng kết quả ``query_understand``; sẽ thay bằng output cuối
    (câu trả lời + metadata ổn định) khi các node sau hoàn thiện.
    """

    answer: str | None = None
    result: QueryUnderstandResult
