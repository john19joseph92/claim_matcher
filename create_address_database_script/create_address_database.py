import sqlite3
from pathlib import Path

import pandas as pd


# -----------------------------
# Configuration
# -----------------------------

INPUT_CSV = "nz_addresses.csv"

OUTPUT_CSV = "addresses_clean.csv"

SQLITE_DB = "nz_addresses.db"


REQUIRED_COLUMNS = [
    "address_id",
    "full_address",
    "suburb_locality",
    "town_city",
    "territorial_authority",
    "address_lifecycle",
    "shape_X",
    "shape_Y",
]


FINAL_COLUMNS = [
    "address_id",
    "full_address",
    "suburb_locality",
    "town_city",
    "territorial_authority",
    "address_lifecycle",
    "longitude",
    "latitude",
]


# -----------------------------
# Load CSV
# -----------------------------

def load_csv(file_path: str) -> pd.DataFrame:
    print("Loading CSV...")

    df = pd.read_csv(
        file_path,
        dtype=str,
        keep_default_na=False
    )

    return df



# -----------------------------
# Select required columns
# -----------------------------

def select_required_columns(df: pd.DataFrame) -> pd.DataFrame:

    missing = set(REQUIRED_COLUMNS) - set(df.columns)

    if missing:
        raise Exception(
            f"Missing columns: {missing}"
        )

    return df[REQUIRED_COLUMNS]



# -----------------------------
# Clean text fields
# -----------------------------

def clean_text(df: pd.DataFrame) -> pd.DataFrame:

    text_columns = [
        "full_address",
        "suburb_locality",
        "town_city",
        "territorial_authority",
    ]

    for col in text_columns:
        df[col] = (
            df[col]
            .str.strip()
            .str.replace(
                r"\s+",
                " ",
                regex=True
            )
        )

    return df


# -----------------------------
# Keep Auckland addresses only
# -----------------------------

def filter_auckland_addresses(df):

    return df[
        df["territorial_authority"]
        .str.lower()
        .eq("auckland")
    ]



# -----------------------------
# Keep current addresses only
# -----------------------------

def filter_current_addresses(df):

    return df[
        df["address_lifecycle"]
        .str.lower()
        .eq("current")
    ]



# -----------------------------
# Validate coordinates
# -----------------------------

def clean_coordinates(df):

    df["longitude"] = pd.to_numeric(
        df["shape_X"],
        errors="coerce"
    )

    df["latitude"] = pd.to_numeric(
        df["shape_Y"],
        errors="coerce"
    )


    # Remove invalid coordinates

    df = df.dropna(
        subset=[
            "longitude",
            "latitude"
        ]
    )


    # Longitude range
    df = df[
        df["longitude"].between(
            -180,
            180
        )
    ]


    # Latitude range
    df = df[
        df["latitude"].between(
            -90,
            90
        )
    ]


    return df



# -----------------------------
# Remove duplicates
# -----------------------------

def remove_duplicates(df):

    before = len(df)

    df = df.drop_duplicates(
        subset=[
            "address_id"
        ]
    )


    after = len(df)

    print(
        f"Removed duplicates: {before-after}"
    )

    return df



# -----------------------------
# Prepare final dataframe
# -----------------------------

def prepare_dataframe(df):

    df = df[
        FINAL_COLUMNS
    ]

    return df



# -----------------------------
# Save cleaned CSV
# -----------------------------

def save_csv(df):

    print(
        "Saving cleaned CSV..."
    )

    df.to_csv(
        OUTPUT_CSV,
        index=False,
        encoding="utf-8"
    )



# -----------------------------
# Create SQLite database
# -----------------------------

def create_database(df):

    print(
        "Creating SQLite database..."
    )

    conn = sqlite3.connect(
        SQLITE_DB
    )


    df.to_sql(
        "addresses",
        conn,
        if_exists="replace",
        index=False
    )


    create_indexes(conn)

    create_search_table(conn)


    conn.close()



# -----------------------------
# Normal indexes
# -----------------------------

def create_indexes(conn):

    cursor = conn.cursor()


    cursor.execute(
        """
        CREATE INDEX idx_address_id
        ON addresses(address_id)
        """
    )


    cursor.execute(
        """
        CREATE INDEX idx_city
        ON addresses(town_city)
        """
    )


    cursor.execute(
        """
        CREATE INDEX idx_suburb
        ON addresses(suburb_locality)
        """
    )


    cursor.execute(
        """
        CREATE INDEX idx_coordinates
        ON addresses(latitude, longitude)
        """
    )


    conn.commit()



# -----------------------------
# Full text search
# -----------------------------

def create_search_table(conn):

    cursor = conn.cursor()

    cursor.execute(
        "DROP TABLE IF EXISTS address_search"
    )


    cursor.execute(
        """
        CREATE VIRTUAL TABLE address_search
        USING fts5(
            full_address,
            suburb_locality,
            town_city,
            content='addresses',
            content_rowid='rowid'
        )
        """
    )


    cursor.execute(
        """
        INSERT INTO address_search(rowid,
                                   full_address,
                                   suburb_locality,
                                   town_city)

        SELECT rowid,
               full_address,
               suburb_locality,
               town_city

        FROM addresses
        """
    )


    conn.commit()



# -----------------------------
# Main ETL
# -----------------------------

def main():

    df = load_csv(
        INPUT_CSV
    )


    df = select_required_columns(
        df
    )


    df = clean_text(
        df
    )

    df = filter_auckland_addresses(
        df
    )


    df = filter_current_addresses(
        df
    )


    df = clean_coordinates(
        df
    )


    df = remove_duplicates(
        df
    )


    df = prepare_dataframe(
        df
    )


    print(
        f"Final records: {len(df)}"
    )


    save_csv(
        df
    )


    create_database(
        df
    )


    print(
        "Completed successfully"
    )



if __name__ == "__main__":
    main()
