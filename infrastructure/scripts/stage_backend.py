from pathlib import Path
import shutil


INFRASTRUCTURE_DIRECTORY = Path(__file__).resolve().parent.parent
REPOSITORY_DIRECTORY = INFRASTRUCTURE_DIRECTORY.parent
SOURCE_BACKEND = REPOSITORY_DIRECTORY / "backend"
STAGING_DIRECTORY = INFRASTRUCTURE_DIRECTORY / ".build" / "backend"
PYTHON_DIRECTORIES = (
    "api",
    "config",
    "core",
    "database",
    "domain",
    "repositories",
    "schemas",
    "services",
    "utils",
)
DATA_FILES = ("nz_addresses.db", "repairers.csv", "service_zones.geojson")


def main() -> None:
    for name in PYTHON_DIRECTORIES:
        source_directory = SOURCE_BACKEND / name
        if not source_directory.is_dir():
            raise FileNotFoundError(f"Missing backend source directory: {source_directory}")

    source_data = SOURCE_BACKEND / "data"
    for name in DATA_FILES:
        source_file = source_data / name
        if not source_file.is_file():
            raise FileNotFoundError(f"Missing required backend data file: {source_file}")

    shutil.rmtree(STAGING_DIRECTORY, ignore_errors=True)
    staged_backend = STAGING_DIRECTORY / "backend"
    staged_backend.mkdir(parents=True)

    shutil.copy2(INFRASTRUCTURE_DIRECTORY / "backend" / "Dockerfile", STAGING_DIRECTORY)
    shutil.copy2(
        INFRASTRUCTURE_DIRECTORY / "backend" / "requirements-runtime.txt",
        STAGING_DIRECTORY,
    )
    shutil.copy2(INFRASTRUCTURE_DIRECTORY / "runtime" / "handler.py", STAGING_DIRECTORY)
    shutil.copy2(
        INFRASTRUCTURE_DIRECTORY / "runtime" / "request_handler.py",
        STAGING_DIRECTORY,
    )
    shutil.copy2(SOURCE_BACKEND / "app.py", staged_backend)

    for name in PYTHON_DIRECTORIES:
        source_directory = SOURCE_BACKEND / name
        target_directory = staged_backend / name
        target_directory.mkdir(parents=True)
        for source_file in source_directory.glob("*.py"):
            shutil.copy2(source_file, target_directory)

    target_data = staged_backend / "data"
    target_data.mkdir()
    for name in DATA_FILES:
        shutil.copy2(source_data / name, target_data)

    print(f"Staged backend files in {STAGING_DIRECTORY}")


if __name__ == "__main__":
    main()
