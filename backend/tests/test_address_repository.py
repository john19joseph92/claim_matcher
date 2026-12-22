import sqlite3

from repositories.address_repository import AddressRepository


def _create_repository():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE addresses (
            address_id INTEGER PRIMARY KEY,
            full_address TEXT NOT NULL,
            suburb_locality TEXT NOT NULL,
            town_city TEXT NOT NULL,
            territorial_authority TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL
        )
        """
    )
    connection.execute(
        """
        INSERT INTO addresses VALUES (
            1,
            '1 Queen Street, Auckland Central, Auckland',
            'Auckland Central',
            'Auckland',
            'Auckland',
            -36.8485,
            174.7633
        )
        """
    )
    connection.execute(
        """
        CREATE VIRTUAL TABLE address_search
        USING fts5(full_address, suburb_locality, town_city)
        """
    )
    connection.execute(
        """
        INSERT INTO address_search(rowid, full_address, suburb_locality, town_city)
        VALUES (
            1,
            '1 Queen Street, Auckland Central, Auckland',
            'Auckland Central',
            'Auckland'
        )
        """
    )
    return connection, AddressRepository(connection)


def test_find_address_by_id_and_exact_text():
    connection, repository = _create_repository()
    try:
        by_id = repository.find_by_id(1)
        exact = repository.find_exact("1 Queen Street, Auckland Central, Auckland")

        assert by_id == exact
        assert by_id is not None
        assert by_id.suburb == "Auckland Central"
        assert by_id.city == "Auckland"
        assert repository.find_by_id(2) is None
        assert repository.find_exact("Unknown address") is None
    finally:
        connection.close()


def test_autocomplete_queries_full_text_index_and_respects_limit():
    connection, repository = _create_repository()
    try:
        results = repository.autocomplete("Queen", limit=1)

        assert len(results) == 1
        assert results[0].address_id == 1
        assert results[0].full_address.startswith("1 Queen")
    finally:
        connection.close()


def test_like_fallback_returns_prefix_matches():
    connection, repository = _create_repository()
    try:
        results = repository.autocomplete_like("1 Queen", limit=2)

        assert [result.address_id for result in results] == [1]
    finally:
        connection.close()


def test_exists_reports_presence():
    connection, repository = _create_repository()
    try:
        assert repository.exists(1)
        assert not repository.exists(2)
    finally:
        connection.close()
