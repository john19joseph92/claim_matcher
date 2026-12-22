from domain.models import Address, AddressSuggestion
from services.address_service import AddressService


class FakeAddressRepository:
    def __init__(self):
        self.suggestions = [AddressSuggestion(1, "1 Queen Street, Auckland")]
        self.address = Address(
            address_id=1,
            full_address="1 Queen Street, Auckland",
            suburb="Auckland Central",
            city="Auckland",
            territorial_authority="Auckland",
            latitude=-36.8485,
            longitude=174.7633,
        )
        self.autocomplete_calls = []
        self.like_calls = []
        self.exact_calls = []
        self.fallback_error = False

    def autocomplete(self, query, limit):
        self.autocomplete_calls.append((query, limit))
        if self.fallback_error:
            raise RuntimeError("FTS query failed")
        return self.suggestions

    def autocomplete_like(self, query, limit):
        self.like_calls.append((query, limit))
        return self.suggestions

    def find_exact(self, address):
        self.exact_calls.append(address)
        return self.address

    def find_by_id(self, address_id):
        return self.address if address_id == self.address.address_id else None

    def exists(self, address_id):
        return address_id == self.address.address_id


def test_autocomplete_normalizes_query_and_preserves_limit():
    repository = FakeAddressRepository()
    service = AddressService(repository)

    results = service.autocomplete("  Queen   Street  ", limit=4)

    assert results == repository.suggestions
    assert repository.autocomplete_calls == [("Queen Street", 4)]


def test_autocomplete_skips_queries_shorter_than_three_characters():
    repository = FakeAddressRepository()
    service = AddressService(repository)

    assert service.autocomplete(" ab ") == []
    assert repository.autocomplete_calls == []
    assert repository.like_calls == []


def test_autocomplete_falls_back_to_like_when_fts_raises():
    repository = FakeAddressRepository()
    repository.fallback_error = True
    service = AddressService(repository)

    assert service.autocomplete("Queen") == repository.suggestions
    assert repository.autocomplete_calls == [("Queen", 10)]
    assert repository.like_calls == [("Queen", 10)]


def test_search_exact_normalizes_query_and_returns_match():
    repository = FakeAddressRepository()
    service = AddressService(repository)
    original = "  1 Queen   Street, Auckland  "

    match = service.search_exact(original)

    assert repository.exact_calls == ["1 Queen Street, Auckland"]
    assert match is not None
    assert match.input == original
    assert match.matched == repository.address.full_address
    assert match.confidence == 1.0
    assert (match.latitude, match.longitude) == (-36.8485, 174.7633)


def test_search_exact_returns_none_when_address_is_not_found():
    repository = FakeAddressRepository()
    repository.address = None

    assert AddressService(repository).search_exact("unknown") is None


def test_address_lookup_helpers_return_values_or_none():
    repository = FakeAddressRepository()
    service = AddressService(repository)

    assert service.get_address(1) == repository.address
    assert service.get_address(2) is None
    assert service.address_exists(1)
    assert not service.address_exists(2)
    assert service.get_coordinates(1) == (-36.8485, 174.7633)
    assert service.get_coordinates(2) is None
