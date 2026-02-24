from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, JSON
from datetime import datetime
from config import config

engine = create_async_engine(config.DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

class MetricSnapshot(Base):
    __tablename__ = "metric_snapshots"
    id             = Column(Integer, primary_key=True)
    timestamp      = Column(DateTime, default=datetime.utcnow)
    accuracy       = Column(Float, default=0.0)
    latency_ms     = Column(Float, default=0.0)
    confidence     = Column(Float, default=0.0)
    tokens_processed = Column(Integer, default=0)
    gpu_util       = Column(Float, default=0.0)
    vram_used_gb   = Column(Float, default=0.0)

class RebuildEvent(Base):
    __tablename__ = "rebuild_events"
    id              = Column(Integer, primary_key=True)
    timestamp       = Column(DateTime, default=datetime.utcnow)
    rebuild_number  = Column(Integer)
    trigger_reason  = Column(String(500))
    accuracy_before = Column(Float)
    accuracy_after  = Column(Float)
    latency_before  = Column(Float)
    latency_after   = Column(Float)
    changes_made    = Column(JSON)
    approved_by     = Column(String(100))

class PermissionRequest(Base):
    __tablename__ = "permission_requests"
    id          = Column(Integer, primary_key=True)
    request_id  = Column(String(100), unique=True)
    timestamp   = Column(DateTime, default=datetime.utcnow)
    action_type = Column(String(100))
    description = Column(Text)
    details     = Column(JSON)
    status      = Column(String(20), default="PENDING")
    resolved_at = Column(DateTime, nullable=True)
    resolved_by = Column(String(100), nullable=True)

class LogEntry(Base):
    __tablename__ = "log_entries"
    id        = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    tag       = Column(String(20))
    message   = Column(Text)
    delta     = Column(String(100), nullable=True)
    meta      = Column(JSON, nullable=True)

class LearningMemory(Base):
    __tablename__ = "learning_memory"
    id           = Column(Integer, primary_key=True)
    timestamp    = Column(DateTime, default=datetime.utcnow)
    pattern_type = Column(String(100))
    pattern_data = Column(JSON)
    success_rate = Column(Float, default=0.0)
    usage_count  = Column(Integer, default=0)
    active       = Column(Boolean, default=True)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
