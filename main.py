from typing import Optional
from fastapi import FastAPI
from sqlmodel import Field, Session, SQLModel, create_engine, select
from sqladmin import Admin, ModelView

# --- Database Configuration ---
# Replace 'root' and 'password' with your local MySQL credentials
sqlite_url = "mysql+pymysql://root:password@localhost:3306/etoro_db"
engine = create_engine(sqlite_url, echo=True)

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str
    email: str

def create_db_and_tables():
    # In a real scenario, we use Alembic for this
    # SQLModel.metadata.create_all(engine)
    pass

app = FastAPI(title="eToro Trading Bot API")

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

@app.get("/health")
def health_check():
    return {"status": "online", "database": "connected"}

# --- Admin Panel ---
admin = Admin(app, engine)

class UserAdmin(ModelView, model=User):
    column_list = [User.id, User.username, User.email]

admin.add_view(UserAdmin)
