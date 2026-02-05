from sqlalchemy import create_engine, Column, String, Integer, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime

SQLALCHEMY_DATABASE_URL = "sqlite:///./zeronorth.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Batch(Base):
    __tablename__ = "batches"
    id = Column(String, primary_key=True, index=True)
    merkle_root = Column(String)
    status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class EBDNFile(Base):
    __tablename__ = "ebdn_files"
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    pdf_hash = Column(String, unique=True, index=True)
    leaf_index = Column(Integer)
    batch_id = Column(String, ForeignKey("batches.id"))

Base.metadata.create_all(bind=engine)