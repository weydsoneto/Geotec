import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'geotech.db')

def migrate():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Add rock_price to pricing
    try:
        c.execute("ALTER TABLE pricing ADD COLUMN rock_price REAL DEFAULT 0.0")
        print("Column 'rock_price' added to pricing.")
    except sqlite3.OperationalError:
        print("Column 'rock_price' already exists in pricing.")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    migrate()
