from datetime import UTC, datetime

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from . import ayar

_sqlite = ayar.DATABASE_URL.startswith("sqlite")
motor = create_engine(
    ayar.DATABASE_URL,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if _sqlite else {},
)

if _sqlite:
    @event.listens_for(motor, "connect")
    def _pragma(baglanti, _):
        c = baglanti.cursor()
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA busy_timeout=5000")
        c.close()

Oturumlar = sessionmaker(motor, expire_on_commit=False)


class Taban(DeclarativeBase):
    pass


def simdi() -> datetime:
    """Veritabanında tüm zamanlar UTC ve saat dilimsiz tutulur."""
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)


def db_al():
    with Oturumlar() as db:
        yield db
