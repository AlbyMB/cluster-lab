import psycopg
import pytest

from coordinator.db import DATABASE_URL


@pytest.fixture(autouse=True)
def empty_tasks_table():
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute(
            """
            DO $$
            BEGIN
                IF to_regclass('tasks') IS NOT NULL THEN
                    TRUNCATE tasks;
                END IF;
            END $$;
            """
        )
    yield