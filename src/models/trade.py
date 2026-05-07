from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field

class Trade(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    instrument_id: int = Field(foreign_key="instrument.id")
    symbol: str
    amount: float
    open_price: float
    close_price: Optional[float] = None
    status: str = Field(default="open")
    created_at: datetime = Field(default_factory=datetime.utcnow)
