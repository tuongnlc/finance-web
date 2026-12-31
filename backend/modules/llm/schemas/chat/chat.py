"""Schema input/output cho endpoint chat (bọc graph)."""

from __future__ import annotations

from pydantic import BaseModel


class ChatInput(BaseModel):
    """Payload user gửi lên."""

    question: str


class ChatOutput(BaseModel):
    """Payload trả về.

    ``answer`` là câu trả lời cuối cho user (do node ``generate_answer`` sinh ra,
    hoặc câu trả lời ngay với ``irrelevant``/``greeting``).
    """

    answer: str | None = None
