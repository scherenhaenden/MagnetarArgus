from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Instrument(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    etoro_id: Optional[int] = Field(default=None, unique=True, index=True)
    symbol: str = Field(unique=True, index=True)
    name: str
    asset_class: str = Field(index=True)
    currency: str = Field(default="USD")
    precision: int = Field(default=2)
    is_tradable: bool = Field(default=True)
    current_price: Optional[float] = Field(default=None)
    updated_at: datetime = Field(default_factory=utcnow)
