from database.connection import SQLiteConnectionManager
from repositories.address_repository import AddressRepository
from services.address_service import AddressService
from config.settings import settings


class Container:

    def __init__(self) -> None:

        database = SQLiteConnectionManager(
            settings.DATABASE_PATH
        )

        connection = database.connection()

        self.address_repository = (
            AddressRepository(
                connection
            )
        )

        self.address_service = (
            AddressService(
                self.address_repository
            )
        )
