import sqlite3

def setup_database():
    conn = sqlite3.connect("school_transport.db")
    c = conn.cursor()

    # Drop existing tables (for fresh reset)
    c.executescript("""
    DROP TABLE IF EXISTS subscriptions;
    DROP TABLE IF EXISTS parents;
    DROP TABLE IF EXISTS buses;
    DROP TABLE IF EXISTS drivers;
    """)

    # Create tables
    c.executescript("""
    CREATE TABLE drivers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT
    );

    CREATE TABLE buses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bus_number TEXT NOT NULL,
        route TEXT,
        arrival_time TEXT,
        driver_id INTEGER,
        FOREIGN KEY(driver_id) REFERENCES drivers(id)
    );

    CREATE TABLE parents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL
    );

    CREATE TABLE subscriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        parent_id INTEGER,
        bus_id INTEGER,
        FOREIGN KEY(parent_id) REFERENCES parents(id),
        FOREIGN KEY(bus_id) REFERENCES buses(id)
    );
    """)

    # Sample data
    c.executescript("""
    INSERT INTO drivers (name, phone) VALUES 
        ('Alice Johnson', '555-1111'),
        ('Bob Smith', '555-2222'),
        ('Carol Davis', '555-3333');

    INSERT INTO buses (bus_number, route, arrival_time, driver_id) VALUES 
        ('1', 'North Route', '7:30 AM', 1),
        ('2', 'East Route', '7:45 AM', 2),
        ('3', 'South Route', '8:00 AM', 3);

    INSERT INTO parents (name, email) VALUES 
        ('John Doe', 'john@example.com'),
        ('Jane Roe', 'jane@example.com');

    INSERT INTO subscriptions (parent_id, bus_id) VALUES 
        (1, 1),
        (2, 2);
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    setup_database()
    print("Database initialized with sample data.")
