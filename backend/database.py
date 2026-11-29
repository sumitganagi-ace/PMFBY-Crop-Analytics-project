
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "pmfby.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def create_tables():

    connection = get_connection()

    # Farmer table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS farmers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            mobile TEXT UNIQUE NOT NULL,
            state TEXT NOT NULL,
            district TEXT NOT NULL,
            village TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Farm details table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS farms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_mobile TEXT NOT NULL,
            farm_name TEXT NOT NULL,
            crop TEXT NOT NULL,
            area REAL NOT NULL,
            village TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (farmer_mobile) REFERENCES farmers(mobile)
        )
    """)

    # Crop image details table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS crop_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id INTEGER NOT NULL,
            farmer_mobile TEXT NOT NULL,
            filename TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (farm_id) REFERENCES farms(id),
            FOREIGN KEY (farmer_mobile) REFERENCES farmers(mobile)
        )
    """)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    create_tables()
    print("Database and all three tables created successfully!")
