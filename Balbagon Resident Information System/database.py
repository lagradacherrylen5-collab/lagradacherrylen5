
import sqlite3
from pathlib import Path

# Database file location
DB_PATH = Path(__file__).parent / "balbagon_resident.db"


def connect_database():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    conn = connect_database()
    cursor = conn.cursor()

    # USERS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            middle_name TEXT,
            last_name TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            user_type TEXT NOT NULL
                CHECK(user_type IN ('Admin', 'Staff')),
            status TEXT DEFAULT 'Pending'
                CHECK(status IN ('Pending', 'Approved', 'Rejected')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # HOUSEHOLDS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS households (
            household_id INTEGER PRIMARY KEY AUTOINCREMENT,
            household_number TEXT UNIQUE,
            sitio_purok TEXT,
            street TEXT,
            barangay TEXT DEFAULT 'Balbagon',
            municipality TEXT,
            province TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # RESIDENTS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS residents (
            resident_id INTEGER PRIMARY KEY AUTOINCREMENT,
            household_id INTEGER NOT NULL,
            first_name TEXT NOT NULL,
            middle_name TEXT,
            last_name TEXT NOT NULL,
            suffix TEXT,
            sex TEXT,
            date_of_birth DATE,
            age INTEGER,
            civil_status TEXT,
            nationality TEXT,
            religion TEXT,
            occupation TEXT,
            contact_number TEXT,
            email TEXT,
            resident_status TEXT DEFAULT 'Active',
            date_registered DATE,
            created_by INTEGER,

            FOREIGN KEY (household_id)
                REFERENCES households(household_id),

            FOREIGN KEY (created_by)
                REFERENCES users(user_id)
        )
    """)

    # RESIDENT DOCUMENTS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS resident_documents (
            document_id INTEGER PRIMARY KEY AUTOINCREMENT,
            resident_id INTEGER NOT NULL,
            document_type TEXT,
            file_path TEXT,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (resident_id)
                REFERENCES residents(resident_id)
        )
    """)

    # ACTIVITY LOGS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            activity TEXT NOT NULL,
            activity_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id)
                REFERENCES users(user_id)
        )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_tables()
    print("Balbagon Resident Database created successfully!")
