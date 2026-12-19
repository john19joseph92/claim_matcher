from database.connection import SQLiteConnectionManager
from repositories.address_repository import AddressRepository
from repositories.zone_repository import ZoneRepository
from repositories.repairer_repository import RepairerRepository
from services.address_service import AddressService
from services.zone_service import ZoneService
from services.repairer_service import RepairerService
from services.claim_location_service import ClaimLocationService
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

        zone_repository = ZoneRepository(
            settings.ZONES_PATH
        )

        self.zone_service = ZoneService(
            zone_repository
        )

        repairer_repository = RepairerRepository(
            settings.REPAIRERS_PATH
        )

        self.repairer_service = RepairerService(
            repairer_repository
        )

        self.claim_location_service = ClaimLocationService(
            address_service=self.address_service,
            zone_service=self.zone_service,
            repairer_service=self.repairer_service,
        )
