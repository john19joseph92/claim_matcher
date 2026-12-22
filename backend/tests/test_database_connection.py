import sqlite3

from database.connection import SQLiteConnectionManager


def test_connection_manager_configures_sqlite_connection(tmp_path):
    database_path = tmp_path / "addresses.db"
    manager = SQLiteConnectionManager(database_path)
    connection = manager.connection()

    try:
        assert manager.connection() is connection
        assert connection.row_factory is sqlite3.Row
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("PRAGMA synchronous").fetchone()[0] == 1
        assert connection.execute("PRAGMA temp_store").fetchone()[0] == 2
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    finally:
        connection.close()
