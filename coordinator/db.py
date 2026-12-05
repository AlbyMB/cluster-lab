import os
from pathlib import Path

from psycopg_pool import ConnectionPool

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://cluster:cluster@localhost:5432/cluster"
)


def make_pool() -> ConnectionPool:
    # open=False: the app opens it explicitly in its lifespan
    return ConnectionPool(DATABASE_URL, min_size=1, max_size=10, open=False)


def initialize_schema(pool: ConnectionPool) -> None:
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    with pool.connection() as conn:
        conn.execute(schema)