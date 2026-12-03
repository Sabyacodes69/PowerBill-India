
"""
=========================================================
POWERBILL INDIA
Database Configuration

File: backend/database.py

Features:
- PostgreSQL connection
- SQLAlchemy engine
- Connection pooling
- Session management
- Database dependency injection
- Transaction management
- Database initialization
- Connection health check

=========================================================
"""

import logging
import os

from contextlib import contextmanager
from typing import Generator

from dotenv import load_dotenv

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
    Session,
)


# ========================================================
# 1. LOAD ENVIRONMENT VARIABLES
# ========================================================

load_dotenv()

logger = logging.getLogger("powerbill.database")


# ========================================================
# 2. DATABASE CONFIGURATION
# ========================================================

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is missing. "
        "Please configure it in your backend .env file."
    )


# ========================================================
# 3. SQLALCHEMY BASE
# ========================================================

Base = declarative_base()


# ========================================================
# 4. DATABASE ENGINE
# ========================================================

engine: Engine = create_engine(
    DATABASE_URL,

    # Connection pooling
    pool_size=5,

    max_overflow=10,

    pool_timeout=30,

    pool_recycle=1800,

    pool_pre_ping=True,

    # SQL logging only in development
    echo=os.getenv("APP_ENV", "development") == "development",

    # Connection health
    connect_args={
        "connect_timeout": 10
    }
)


# ========================================================
# 5. SESSION FACTORY
# ========================================================

SessionLocal = sessionmaker(
    bind=engine,

    autocommit=False,

    autoflush=False,

    expire_on_commit=False,

)


# ========================================================
# 6. DATABASE DEPENDENCY
# ========================================================

def get_db() -> Generator[Session, None, None]:

    """
    Provides a database session to FastAPI endpoints.

    Automatically closes the session after request completion.

    Usage:

        @router.get("/example")
        def example(db: Session = Depends(get_db)):
            ...
    """

    db = SessionLocal()

    try:

        yield db

    except Exception:

        db.rollback()

        logger.exception(
            "Database transaction failed."
        )

        raise

    finally:

        db.close()


# ========================================================
# 7. DATABASE CONNECTION TEST
# ========================================================

def check_database_connection() -> bool:

    """
    Checks whether PostgreSQL is reachable.
    """

    try:

        with engine.connect() as connection:

            connection.execute(text("SELECT 1"))

        logger.info(
            "PostgreSQL connection successful."
        )

        return True

    except Exception:

        logger.exception(
            "PostgreSQL connection failed."
        )

        return False


# ========================================================
# 8. CREATE DATABASE TABLES
# ========================================================

def create_tables():

    """
    Creates tables registered with SQLAlchemy Base.

    Import models before calling this function so
    their table definitions are registered.

    For production, use Alembic migrations instead.
    """

    try:

        # Register application models
        import models  # noqa: F401

        Base.metadata.create_all(bind=engine)

        logger.info(
            "Database tables checked successfully."
        )

    except Exception:

        logger.exception(
            "Database table initialization failed."
        )

        raise


# ========================================================
# 9. DATABASE INITIALIZATION
# ========================================================

def initialize_database():

    """
    Checks database connectivity.

    Creates registered tables for initial development.
    """

    if not check_database_connection():

        raise RuntimeError(
            "Unable to connect to PostgreSQL."
        )

    create_tables()


# ========================================================
# 10. TRANSACTION CONTEXT MANAGER
# ========================================================

@contextmanager
def database_transaction():

    """
    Provides a transaction-managed database session.

    Example:

        with database_transaction() as db:
            db.add(record)

    Automatically commits on success and rolls back
    on failure.
    """

    db = SessionLocal()

    try:

        yield db

        db.commit()

    except Exception:

        db.rollback()

        logger.exception(
            "Database transaction rolled back."
        )

        raise

    finally:

        db.close()


# ========================================================
# 11. DATABASE INFORMATION
# ========================================================

def get_database_info():

    """
    Returns safe database status information.

    Does not expose credentials or connection strings.
    """

    return {

        "database_type": "PostgreSQL",

        "connection_status": (
            "connected"
            if check_database_connection()
            else "disconnected"
        ),

        "pool_size": engine.pool.size(),

        "checked_out_connections": (
            engine.pool.checkedout()
        ),

    }


# ========================================================
# END OF DATABASE CONFIGURATION
# ========================================================
