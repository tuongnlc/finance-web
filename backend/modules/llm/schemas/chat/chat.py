"""Schema input cho endpoint chat (bọc graph)."""

from __future__ import annotations

from pydantic import BaseModel
 

class ChatInput(BaseModel):
    """Payload user gửi lên."""

    question: str
