"""Shared type aliases (named types_ to avoid shadowing the standard library's `types`)."""

from typing import Any

import psycopg
from psycopg.rows import DictRow

# A psycopg connection whose rows come back as dicts (row_factory=dict_row).
# A plain alias, not a `type` statement, so it also works at runtime: DBConn.connect(...).
DBConn = psycopg.Connection[DictRow]

# A JSON object: job payloads and results.
JSONDict = dict[str, Any]
