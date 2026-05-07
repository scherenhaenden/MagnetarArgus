from sqlmodel import create_engine, Session, SQLModel
from src.core.config import settings

engine = create_engine(settings.database_url, echo=False)

def get_session():
    with Session(engine) as session:
        yield session

def init_db():
    # In production, use Alembic. This is for dev auto-generation.
    SQLModel.metadata.create_all(engine)
