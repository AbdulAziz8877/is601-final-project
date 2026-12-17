
import json
import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "db.sqlite"
JSON_PATH = BASE_DIR / "example_orders.json"


def get_connection():
    """Connect to SQLite and enable foreign keys."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables(conn):
    """Create the four database tables."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            price REAL NOT NULL CHECK (price >= 0)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            timestamp INTEGER NOT NULL,
            notes TEXT,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id)
                ON DELETE CASCADE,
            FOREIGN KEY (item_id) REFERENCES items(id)
        )
    """)


def get_or_create_customer(conn, name, phone):
    """Return the ID of an existing or new customer."""
    customer = conn.execute(
        "SELECT id, name FROM customers WHERE phone = ?",
        (phone,)
    ).fetchone()

    if customer:
        if customer[1] != name:
            raise ValueError("Conflicting customer names.")
        return customer[0]

    cursor = conn.execute(
        "INSERT INTO customers (name, phone) VALUES (?, ?)",
        (name, phone)
    )

    return cursor.lastrowid


def get_or_create_item(conn, name, price):
    """Return the ID of an existing or new menu item."""
    item = conn.execute(
        "SELECT id, price FROM items WHERE name = ?",
        (name,)
    ).fetchone()

    if item:
        if item[1] != price:
            raise ValueError(f"Conflicting prices for {name}.")
        return item[0]

    cursor = conn.execute(
        "INSERT INTO items (name, price) VALUES (?, ?)",
        (name, price)
    )

    return cursor.lastrowid


def import_orders(conn):
    """Import the original JSON orders into SQLite."""
    with open(JSON_PATH, encoding="utf-8") as file:
        orders = json.load(file)

    for order in orders:
        customer_id = get_or_create_customer(
            conn,
            order["name"],
            order["phone"]
        )

        cursor = conn.execute(
            """
            INSERT INTO orders (customer_id, timestamp, notes)
            VALUES (?, ?, ?)
            """,
            (
                customer_id,
                order["timestamp"],
                order.get("notes")
            )
        )

        order_id = cursor.lastrowid

        for item in order["items"]:
            item_id = get_or_create_item(
                conn,
                item["name"],
                item["price"]
            )

            conn.execute(
                """
                INSERT INTO order_items (order_id, item_id)
                VALUES (?, ?)
                """,
                (order_id, item_id)
            )


def print_summary(conn):
    """Display the number of records in each table."""
    tables = ["customers", "items", "orders", "order_items"]

    print("\nDATABASE SUMMARY")

    for table in tables:
        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table}: {count}")


def main():
    """Initialize the database using the sample data."""
    if DB_PATH.exists():
        print("Database already exists. No changes made.")
        return

    conn = get_connection()

    try:
        with conn:
            conn.execute("BEGIN")
            create_tables(conn)
            import_orders(conn)

        print("Database initialized successfully.")
        print_summary(conn)

    except (sqlite3.Error, ValueError, KeyError, OSError):
        conn.close()
        DB_PATH.unlink(missing_ok=True)
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()
