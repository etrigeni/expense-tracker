from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool

from app.config import settings

# Postgres is Supabase behind pgBouncer: pgBouncer does the pooling, so the app opens a
# connection per request (NullPool) instead of holding one that a sleeping serverless
# instance would leave stale.
engine_options = {}
if settings.DATABASE_URL.startswith("postgresql"):
    engine_options = {
        "poolclass": NullPool,
        "connect_args": {
            "statement_cache_size": 0,  # Disable prepared statements for pgBouncer
            "prepared_statement_cache_size": 0,
        },
    }

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.ENVIRONMENT == "development",
    future=True,
    **engine_options,
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Base class for models
Base = declarative_base()


async def get_db():
    """Dependency for getting async database sessions"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
