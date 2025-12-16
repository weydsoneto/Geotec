import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'geotech.db')

def migrate():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Add expected_start_date
    try:
        c.execute("ALTER TABLE points ADD COLUMN expected_start_date DATE")
        print("Column 'expected_start_date' added.")
    except sqlite3.OperationalError:
        print("Column 'expected_start_date' already exists.")
        
    # Add expected_end_date
    try:
        c.execute("ALTER TABLE points ADD COLUMN expected_end_date DATE")
        print("Column 'expected_end_date' added.")
    except sqlite3.OperationalError:
        print("Column 'expected_end_date' already exists.")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    migrate()
