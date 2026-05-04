from sqlalchemy import Column, Integer, String, Text, DateTime, func
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from config import DATABASE_URL


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    repo_url = Column(String(512), unique=True, nullable=False, index=True)
    repo_name = Column(String(256), nullable=False)
    repo_url_hash = Column(String(64), unique=True, nullable=False, index=True)
    report_md = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, expire_on_commit=False)
