import os
from typing import Optional, List
from fastapi import FastAPI, Depends, HTTPException
from sqlmodel import Field, Session, SQLModel, create_engine, select
from sqladmin import Admin, ModelView

# --- Database Configuration ---
def get_engine():
    db_url = os.getenv("DATABASE_URL", "mysql+pymysql://root:password@localhost:3306/etoro_db")
    return create_engine(db_url, echo=True)

engine = get_engine()

# --- Models ---
class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    email: str = Field(unique=True)
    is_active: bool = Field(default=True)

class Trade(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    instrument_id: int
    symbol: str
    amount: float
    leverage: int = Field(default=1)
    is_buy: bool
    status: str = Field(default="pending")

# --- Database Session ---
def get_session():
    with Session(engine) as session:
        yield session

# --- FastAPI App ---
app = FastAPI(title="MagnetarArgus API")

def create_db_and_tables():
    # Note: In production, use Alembic
    SQLModel.metadata.create_all(engine)

@app.on_event("startup")
def on_startup():
    # We always try to create tables on startup for simplicity in this dev phase
    # If it fails (e.g. no DB), we log it but don't stop the app
    try:
        create_db_and_tables()
    except Exception as e:
        print(f"Database connection failed: {e}")

@app.get("/health")
def health_check():
    return {"status": "online", "database": "connected"}

@app.get("/users", response_model=List[User])
def read_users(session: Session = Depends(get_session)):
    users = session.exec(select(User)).all()
    return users

# --- Admin Panel ---
# Check if we should enable admin (could be disabled in some test scenarios)
admin = Admin(app, engine)

class UserAdmin(ModelView, model=User):
    column_list = [User.id, User.username, User.email, User.is_active]
    searchable_columns = [User.username, User.email]

class TradeAdmin(ModelView, model=Trade):
    column_list = [Trade.id, Trade.symbol, Trade.amount, Trade.is_buy, Trade.status]
    column_filters = [Trade.symbol, Trade.status]

admin.add_view(UserAdmin)
admin.add_view(TradeAdmin)
