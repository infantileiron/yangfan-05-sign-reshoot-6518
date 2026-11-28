from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, utcnow


class FlowRecord(Base):
    __tablename__ = "flow_records"
    seq: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    record_id: Mapped[str] = mapped_column(String(120), unique=True)
    sign_id: Mapped[str] = mapped_column(String(120), index=True)
    sample_id: Mapped[str] = mapped_column(String(120), index=True)
    station: Mapped[str] = mapped_column(String(120))
    batch: Mapped[str] = mapped_column(String(100))
    author: Mapped[str] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class IdentityState(Base):
    __tablename__ = "identity_state"
    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[int] = mapped_column(default=0)
