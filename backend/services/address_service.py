from repositories.address_repository import AddressRepository

from domain.models import (
    Address,
    AddressMatch,
    AddressSuggestion,
)


class AddressService:

    def __init__(
        self,
        repository: AddressRepository,
    ) -> None:

        self._repository = repository

    @staticmethod
    def _normalize_query(
        query: str,
    ) -> str:
        return " ".join(
            query.strip().split()
        )

    def autocomplete(
        self,
        query: str,
        limit: int = 10,
    ) -> list[AddressSuggestion]:
        query = self._normalize_query(query)
        if len(query) < 3:
            return []

        try:
            return self._repository.autocomplete(
                query,
                limit,
            )
        except Exception:
            return self._repository.autocomplete_like(
                query,
                limit,
            )

    def get_address(
        self,
        address_id: int,
    ) -> Address | None:

        return self._repository.find_by_id(
            address_id
        )

    def get_exact_address(
        self,
        address: str,
    ) -> Address | None:

        address = self._normalize_query(
            address
        )

        return self._repository.find_exact(
            address
        )

    def search_exact(
        self,
        address: str,
    ) -> AddressMatch | None:
        exact = self.get_exact_address(address)
        if exact is None:
            return None

        return AddressMatch(
            address_id=exact.address_id,
            input=address,
            matched=exact.full_address,
            confidence=1.0,
            latitude=exact.latitude,
            longitude=exact.longitude,
        )

    def address_exists(
        self,
        address_id: int,
    ) -> bool:

        return self._repository.exists(
            address_id
        )

    def get_coordinates(
        self,
        address_id: int,
    ) -> tuple[float, float] | None:
        """ Get coordinates of address """
        address = self.get_address(
            address_id
        )
        if address is None:
            return None

        return (
            address.latitude,
            address.longitude,
        )
