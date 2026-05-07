from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AccountSnapshot(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    total_equity: float
    realized_equity: float
    unrealized_equity: float
    available_margin: float
    margin_used: float
    captured_at: datetime = Field(default_factory=utcnow, index=True)
