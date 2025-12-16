import sqlite3
import pandas as pd
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'geotech.db')

def get_connection():
    """Retorna uma conexão com o banco de dados SQLite."""
    conn = sqlite3.connect(DB_PATH)
    return conn

def init_db():
    """Inicializa as tabelas do banco de dados se não existirem."""
    conn = get_connection()
    c = conn.cursor()

    # Tabela: ServiceOrders (Ordens de Serviço)
    c.execute('''
        CREATE TABLE IF NOT EXISTS service_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            client TEXT NOT NULL,
            start_date DATE,
            description TEXT
        )
    ''')

    # Tabela: Pricing (Tabela de Preços)
    c.execute('''
        CREATE TABLE IF NOT EXISTS pricing (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            install_price REAL DEFAULT 0.0,
            meter_price REAL DEFAULT 0.0,
            rock_price REAL DEFAULT 0.0,
            collection_price REAL DEFAULT 0.0,
            description TEXT
        )
    ''')

    # Tabela: Points (Pontos de Sondagem)
    c.execute('''
        CREATE TABLE IF NOT EXISTS points (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            service_order_id INTEGER,
            pricing_id INTEGER,
            expected_depth REAL,
            expected_start_date DATE,
            expected_end_date DATE,
            status TEXT DEFAULT 'Pending', -- Pending, Done
            FOREIGN KEY (service_order_id) REFERENCES service_orders (id),
            FOREIGN KEY (pricing_id) REFERENCES pricing (id)
        )
    ''')

    # Tabela: ExecutionData (Dados de Campo)
    c.execute('''
        CREATE TABLE IF NOT EXISTS execution_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            point_id INTEGER UNIQUE,
            execution_date DATE,
            latitude REAL,
            longitude REAL,
            vegetation_type TEXT,
            has_trail BOOLEAN,
            trail_meters REAL DEFAULT 0.0,
            drilled_depth REAL,
            FOREIGN KEY (point_id) REFERENCES points (id)
        )
    ''')
    
    # Tabela: Users (Usuários)
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL -- 'admin' or 'operator'
        )
    ''')
    
    # Tabela: TopographyData (Dados de Topografia)
    c.execute('''
        CREATE TABLE IF NOT EXISTS topography_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            point_id INTEGER UNIQUE,
            latitude REAL,
            longitude REAL,
            vegetation_type TEXT,
            has_trail BOOLEAN,
            trail_meters REAL DEFAULT 0.0,
            FOREIGN KEY (point_id) REFERENCES points (id)
        )
    ''')
    
    # SEED INITIAL USERS
    # Check if admin exists
    c.execute("SELECT id FROM users WHERE username = 'admin'")
    if not c.fetchone():
        # Password 'admin123' -> SHA256 hashed (simple for demo)
        # Using python hashlib for portability in this script
        import hashlib
        admin_pass = hashlib.sha256("admin123".encode()).hexdigest()
        c.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", 
                  ('admin', admin_pass, 'admin'))
                  
    # Check if operator exists
    c.execute("SELECT id FROM users WHERE username = 'operador'")
    if not c.fetchone():
        # Password '1234'
        op_pass = hashlib.sha256("1234".encode()).hexdigest()
        c.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", 
                  ('operador', op_pass, 'operator'))

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Banco de dados inicializado com sucesso.")
