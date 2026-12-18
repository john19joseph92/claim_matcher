from dataclasses import dataclass
from pathlib import Path
import os


BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(slots=True)
class Settings:

    APP_NAME: str = "Claim Matcher API"

    DEBUG: bool = os.getenv("DEBUG", "False") == "True"

    DATABASE_PATH: Path = (
        BASE_DIR
        / "data"
        / "nz_addresses.db"
    )

    REPAIRERS_PATH: Path = (
        BASE_DIR
        / "data"
        / "repairers.csv"
    )

    ZONES_PATH: Path = (
        BASE_DIR
        / "data"
        / "service_zones.geojson"
    )

    LOG_LEVEL: str = os.getenv(
        "LOG_LEVEL",
        "INFO"
    )


settings = Settings()
