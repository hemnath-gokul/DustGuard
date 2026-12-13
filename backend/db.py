"""Persistence. Wallet IDs are application permissions, never proof of Bitcoin ownership."""

import os
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


def now() -> int:
    return int(datetime.now(UTC).timestamp())


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(12), default="user")
    __table_args__ = (CheckConstraint("role IN ('user','analyst','admin')"),)


class Login(Base):
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    family: Mapped[str] = mapped_column(String(64), index=True)
    access: Mapped[str] = mapped_column(String(64), unique=True)
    refresh: Mapped[str] = mapped_column(String(64), unique=True)
    csrf: Mapped[str] = mapped_column(String(64))
    expires: Mapped[int] = mapped_column(BigInteger)
    until: Mapped[int] = mapped_column(BigInteger)
    revoked: Mapped[bool] = mapped_column(default=False)


class Wallet(Base):
    __tablename__ = "wallets"
    id: Mapped[int] = mapped_column(primary_key=True)
    user: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    label: Mapped[str] = mapped_column(String(60))
    address: Mapped[str] = mapped_column(String(90), index=True)
    created: Mapped[int] = mapped_column(BigInteger, default=now)
    synced: Mapped[bool] = mapped_column(default=False)
    __table_args__ = (UniqueConstraint("user", "address"), {"sqlite_autoincrement": True})


class Output(Base):
    __tablename__ = "outputs"
    key: Mapped[str] = mapped_column(String(90), primary_key=True)
    address: Mapped[str] = mapped_column(String(90), index=True)
    sats: Mapped[int] = mapped_column(BigInteger)
    txid: Mapped[str] = mapped_column(String(64), index=True)
    vout: Mapped[int] = mapped_column(Integer)
    network: Mapped[str] = mapped_column(String(10))
    height: Mapped[int | None]
    block: Mapped[str | None] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(15))
    coinbase: Mapped[bool] = mapped_column(Boolean)
    seen: Mapped[int] = mapped_column(BigInteger)
    risk: Mapped[dict] = mapped_column(JSON)
    __table_args__ = (
        UniqueConstraint("network", "txid", "vout"),
        CheckConstraint("sats>=0 AND vout>=0"),
    )


class Quarantine(Base):
    __tablename__ = "quarantines"
    id: Mapped[int] = mapped_column(primary_key=True)
    wallet: Mapped[int] = mapped_column(ForeignKey("wallets.id", ondelete="CASCADE"))
    output: Mapped[str] = mapped_column(ForeignKey("outputs.key", ondelete="CASCADE"))
    created: Mapped[int] = mapped_column(BigInteger, default=now)
    active: Mapped[bool] = mapped_column(default=True)
    __table_args__ = (UniqueConstraint("wallet", "output"),)


class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(primary_key=True)
    wallet: Mapped[int] = mapped_column(ForeignKey("wallets.id", ondelete="CASCADE"))
    output: Mapped[str] = mapped_column(ForeignKey("outputs.key", ondelete="CASCADE"))
    message: Mapped[str] = mapped_column(String(120))
    created: Mapped[int] = mapped_column(BigInteger, default=now)
    __table_args__ = (Index("ix_alert_wallet_id", "wallet", "id"), {"sqlite_autoincrement": True})


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    user: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    txid: Mapped[str] = mapped_column(String(64), index=True)
    evidence: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="pending")
    created: Mapped[int] = mapped_column(BigInteger, default=now)
    modified: Mapped[int] = mapped_column(BigInteger, default=now)
    __table_args__ = (UniqueConstraint("user", "txid"),)


class Audit(Base):
    __tablename__ = "audit"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(50))
    resource: Mapped[int]
    created: Mapped[int] = mapped_column(BigInteger, default=now)


class Checkpoint(Base):
    __tablename__ = "checkpoint"
    id: Mapped[int] = mapped_column(primary_key=True)
    mode: Mapped[str] = mapped_column(String(12))
    height: Mapped[int] = mapped_column(default=-1)
    tip: Mapped[str] = mapped_column(String(64), default="")
    fingerprint: Mapped[str] = mapped_column(String(64), default="")
    updated: Mapped[int] = mapped_column(BigInteger, default=0)
    failed: Mapped[bool] = mapped_column(default=True)
    threshold: Mapped[int] = mapped_column(default=50)


def provider():
    mode = os.environ.get("DG_MODE", "regtest")
    if mode not in ("demo", "regtest"):
        raise ValueError("Unsupported network")
    return mode


def database(url: str, **options):
    if str(url).startswith("postgresql"):
        # Keep the local concurrency target warm, without unbounded connection growth.
        options.update(pool_size=25, max_overflow=0, pool_timeout=10, pool_use_lifo=True)
    engine = create_engine(url, pool_pre_ping=True, hide_parameters=True, **options)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def configure(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=15000")

    return sessionmaker(bind=engine, expire_on_commit=False)


def url():
    if secret := os.getenv("DG_DB_PASSWORD_FILE"):
        password = quote(Path(secret).read_text().strip(), safe="")
        return f"postgresql+psycopg://dustguard:{password}@db/dustguard"
    return os.environ.get("DATABASE_URL", f"sqlite:///dustguard-{provider()}.db")


Session = database(url())


@contextmanager
def transaction(factory=Session, *, write=True):
    with factory.begin() as db:
        if write and db.get_bind().dialect.name == "sqlite":
            db.connection().exec_driver_sql("BEGIN IMMEDIATE")
        yield db


def checkpoint(db):
    cp = db.get(Checkpoint, 1)
    if not cp or cp.mode != provider():
        raise ValueError("Database uninitialized or network mismatch")
    return cp


def fresh(cp):
    return not cp.failed and 0 <= now() - cp.updated <= 45
