import sqlite3
import os
import sys

# Ensure we can import db module if needed, but direct text manipulation is safer for migration scripts usually
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'geotech.db')

def migrate():
    print(f"Migrating database at {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # 1. Update POINTS table
    # Add expected_rock_depth
    try:
        c.execute("ALTER TABLE points ADD COLUMN expected_rock_depth REAL DEFAULT 0.0")
        print("Column 'expected_rock_depth' added to points.")
    except sqlite3.OperationalError:
        print("Column 'expected_rock_depth' already exists in points.")
        
    # Add expected_collection_count
    try:
        c.execute("ALTER TABLE points ADD COLUMN expected_collection_count INTEGER DEFAULT 0")
        print("Column 'expected_collection_count' added to points.")
    except sqlite3.OperationalError:
        print("Column 'expected_collection_count' already exists in points.")

    # 2. Update EXECUTION_DATA table
    # Add rock_depth
    try:
        c.execute("ALTER TABLE execution_data ADD COLUMN rock_depth REAL DEFAULT 0.0")
        print("Column 'rock_depth' added to execution_data.")
    except sqlite3.OperationalError:
        print("Column 'rock_depth' already exists in execution_data.")

    # Add collection_count
    try:
        c.execute("ALTER TABLE execution_data ADD COLUMN collection_count INTEGER DEFAULT 0")
        print("Column 'collection_count' added to execution_data.")
    except sqlite3.OperationalError:
        print("Column 'collection_count' already exists in execution_data.")

    conn.commit()
    conn.close()
    print("Migration finished.")

if __name__ == "__main__":
    migrate()
