import logging

import psycopg2
from psycopg2 import extras as psycopg2_extras
from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import sessionmaker, Session

from config.settings import DatabaseConfig

logger = logging.getLogger(__name__)


def get_engine(db_config: DatabaseConfig) -> Engine:
    url = (
        f"postgresql+psycopg2://{db_config.user}:{db_config.password}"
        f"@{db_config.host}:{db_config.port}/{db_config.name}"
    )
    engine = create_engine(
        url,
        pool_size=db_config.pool_size,
        max_overflow=db_config.pool_overflow,
        pool_pre_ping=True,
    )
    logger.info("Engine created for %s:%s/%s", db_config.host, db_config.port, db_config.name)
    return engine


def get_session(engine: Engine) -> Session:
    return sessionmaker(bind=engine)()


def get_raw_connection(db_config: DatabaseConfig):
    conn = psycopg2.connect(
        host=db_config.host,
        port=db_config.port,
        dbname=db_config.name,
        user=db_config.user,
        password=db_config.password,
    )
    conn.autocommit = False
    return conn
