from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class WatchlistAsset(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    instrument_id: int = Field(foreign_key="instrument.id", index=True)
    target_price: Optional[float] = Field(default=None)
    desired_allocation: Optional[float] = Field(default=None)
    thesis: str = Field(default="")
    status: str = Field(default="watching", index=True)
    created_at: datetime = Field(default_factory=utcnow)
