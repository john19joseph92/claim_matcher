import sqlite3
from pathlib import Path

from config.settings import settings


class SQLiteConnectionManager:

    def __init__(
        self,
        database_path: Path,
    ) -> None:

        self._database_path = database_path

        self._connection = self._create_connection()


    def _create_connection(
        self,
    ) -> sqlite3.Connection:

        connection = sqlite3.connect(
            self._database_path,
            check_same_thread=False,
        )

        connection.row_factory = sqlite3.Row

        self._configure(connection)

        return connection


    @staticmethod
    def _configure(
        connection: sqlite3.Connection,
    ) -> None:

        connection.execute(
            "PRAGMA journal_mode=WAL;"
        )

        connection.execute(
            "PRAGMA synchronous=NORMAL;"
        )

        connection.execute(
            "PRAGMA foreign_keys=ON;"
        )

        connection.execute(
            "PRAGMA temp_store=MEMORY;"
        )


    def connection(
        self,
    ) -> sqlite3.Connection:

        return self._connection
