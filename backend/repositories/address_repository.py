from sqlite3 import Connection

from domain.models import (
    Address,
    AddressSuggestion,
)


class AddressRepository:

    def __init__(
        self,
        connection: Connection,
    ) -> None:

        self._connection = connection

    @staticmethod
    def _to_address(
        row,
    ) -> Address:
        return Address(
            address_id=row["address_id"],
            full_address=row["full_address"],
            suburb=row["suburb_locality"],
            city=row["town_city"],
            territorial_authority=row[
                "territorial_authority"
            ],
            latitude=row["latitude"],
            longitude=row["longitude"],
        )

    def find_by_id(
        self,
        address_id: int,
    ) -> Address | None:

        cursor = self._connection.execute(
            """
            SELECT *
            FROM addresses
            WHERE address_id = ?
            """,
            (address_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return self._to_address(row)

    def find_exact(
        self,
        address: str,
    ) -> Address | None:
        cursor = self._connection.execute(
            """
            SELECT *
            FROM addresses
            WHERE full_address = ?
            LIMIT 1
            """,
            (address,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return self._to_address(row)

    def autocomplete(
        self,
        query: str,
        limit: int = 10,
    ) -> list[AddressSuggestion]:
        cursor = self._connection.execute(
            """
            SELECT
                a.address_id,
                a.full_address
            FROM address_search s
            JOIN addresses a
            ON a.rowid = s.rowid
            WHERE s.full_address MATCH ?
            LIMIT ?
            """,
            (
                f"{query}*",
                limit,
            ),
        )
        rows = cursor.fetchall()
        return [
            AddressSuggestion(
                address_id=row["address_id"],
                full_address=row["full_address"],
            )
            for row in rows
        ]

    def autocomplete_like(
        self,
        query: str,
        limit: int = 10,
    ) -> list[AddressSuggestion]:
        """ Fallback to avoid exception when special chars occur """

        cursor = self._connection.execute(
            """
            SELECT
                address_id,
                full_address
            FROM addresses
            WHERE full_address
            LIKE ?
            LIMIT ?
            """,
            (
                f"{query}%",
                limit,
            ),
        )
        rows = cursor.fetchall()
        return [
            AddressSuggestion(
                address_id=row["address_id"],
                full_address=row["full_address"],
            )
            for row in rows
        ]

    def exists(
        self,
        address_id: int,
    ) -> bool:

        cursor = self._connection.execute(
            """
            SELECT 1
            FROM addresses
            WHERE address_id = ?
            LIMIT 1
            """,
            (address_id,),
        )
        return cursor.fetchone() is not None
