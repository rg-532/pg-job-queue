"""Database connection settings shared by the API and the worker."""

import os


def database_url() -> str:
    """Postgres connection URL, taken from the DATABASE_URL environment variable."""
    try:
        return os.environ["DATABASE_URL"]
    except KeyError:
        raise RuntimeError("DATABASE_URL is not set") from None
