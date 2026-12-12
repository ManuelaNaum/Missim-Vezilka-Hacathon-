from sqlalchemy import create_engine, ForeignKey, String, Float, DateTime, Integer, Boolean, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from app.config import settings

class Base(DeclarativeBase):
    pass

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, future=True, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

class EnergyDataset(Base):
    __tablename__ = "energy_datasets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    data_type: Mapped[str] = mapped_column(String(20))
    source: Mapped[str] = mapped_column(String(255), default="user upload")
    record_count: Mapped[int] = mapped_column(Integer)
    coverage_start: Mapped[str] = mapped_column(String(40))
    coverage_end: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    records: Mapped[list["EnergyRecord"]] = relationship(cascade="all, delete-orphan")

class EnergyRecord(Base):
    __tablename__ = "energy_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("energy_datasets.id", ondelete="CASCADE"), index=True)
    timestamp: Mapped[str] = mapped_column(String(40), index=True)
    consumption_kwh: Mapped[float] = mapped_column(Float)

class ElectricityPrice(Base):
    __tablename__ = "electricity_prices"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    timestamp: Mapped[str] = mapped_column(String(40), index=True)
    market: Mapped[str] = mapped_column(String(40), index=True)
    price_eur_mwh: Mapped[float] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(255), default="FINKI Energy Time Series")

class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_type: Mapped[str] = mapped_column(String(80), index=True)
    entity_type: Mapped[str] = mapped_column(String(80))
    entity_id: Mapped[str] = mapped_column(String(80))
    details: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True))

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
