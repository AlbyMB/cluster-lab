import os

from psycopg_pool import ConnectionPool

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://cluster:cluster@localhost:5432/cluster"
)


def make_pool() -> ConnectionPool:
    # open=False: the app opens it explicitly in its lifespan
    return ConnectionPool(DATABASE_URL, min_size=1, max_size=10, open=False)