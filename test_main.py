
import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Create a temporary database for each test."""
    db_path = tmp_path / "test_db.sqlite"

    def get_test_connection():
        conn = sqlite3.connect(db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    # Copy only the database schema, not the original data.
    with closing(main.get_connection()) as source:
        schema = source.execute(
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY rowid
            """
        ).fetchall()

    with closing(get_test_connection()) as conn:
        with conn:
            for table in schema:
                conn.execute(table[0])

            conn.execute(
                """
                INSERT INTO customers (id, name, phone)
                VALUES (?, ?, ?)
                """,
                (1, "Test Customer", "201-555-1000")
            )

            conn.executemany(
                """
                INSERT INTO items (id, name, price)
                VALUES (?, ?, ?)
                """,
                [
                    (1, "Masala Dosa", 10.95),
                    (2, "Cheese Dosa", 12.95)
                ]
            )

    monkeypatch.setattr(
        main,
        "get_connection",
        get_test_connection
    )

    with TestClient(main.app) as test_client:
        yield test_client


def sample_order():
    """Return a sample order for testing."""
    return {
        "customer_id": 1,
        "timestamp": 1702219784,
        "notes": "Extra spicy",
        "item_ids": [1, 2]
    }


# Home endpoint test
def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to the Dosa Restaurant API"
    }


# Customer endpoint tests
def test_create_customer(client):
    response = client.post(
        "/customers",
        json={
            "name": "New Customer",
            "phone": "201-555-2000"
        }
    )

    assert response.status_code == 201
    assert response.json()["name"] == "New Customer"
    assert response.json()["phone"] == "201-555-2000"
    assert response.json()["id"] > 0


def test_get_customer(client):
    response = client.get("/customers/1")

    assert response.status_code == 200
    assert response.json()["name"] == "Test Customer"
    assert response.json()["phone"] == "201-555-1000"


def test_update_customer(client):
    response = client.put(
        "/customers/1",
        json={
            "name": "Updated Customer",
            "phone": "201-555-3000"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Customer"

    response = client.get("/customers/1")
    assert response.json()["phone"] == "201-555-3000"


def test_delete_customer(client):
    response = client.delete("/customers/1")

    assert response.status_code == 204
    assert response.content == b""

    response = client.get("/customers/1")
    assert response.status_code == 404


def test_duplicate_customer_phone(client):
    response = client.post(
        "/customers",
        json={
            "name": "Duplicate Customer",
            "phone": "201-555-1000"
        }
    )

    assert response.status_code == 409


def test_invalid_customer_phone(client):
    response = client.post(
        "/customers",
        json={
            "name": "Invalid Customer",
            "phone": "12345"
        }
    )

    assert response.status_code == 422


def test_customer_not_found(client):
    response = client.get("/customers/99999")

    assert response.status_code == 404


def test_update_missing_customer(client):
    response = client.put(
        "/customers/99999",
        json={
            "name": "Missing Customer",
            "phone": "201-555-4000"
        }
    )

    assert response.status_code == 404


def test_delete_missing_customer(client):
    response = client.delete("/customers/99999")

    assert response.status_code == 404


# Item endpoint tests
def test_create_item(client):
    response = client.post(
        "/items",
        json={
            "name": "Onion Dosa",
            "price": 11.95
        }
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Onion Dosa"
    assert response.json()["price"] == 11.95
    assert response.json()["id"] > 0


def test_get_item(client):
    response = client.get("/items/1")

    assert response.status_code == 200
    assert response.json()["name"] == "Masala Dosa"
    assert response.json()["price"] == 10.95


def test_update_item(client):
    response = client.put(
        "/items/1",
        json={
            "name": "Special Masala Dosa",
            "price": 13.95
        }
    )

    assert response.status_code == 200
    assert response.json()["price"] == 13.95

    response = client.get("/items/1")
    assert response.json()["name"] == "Special Masala Dosa"


def test_delete_item(client):
    response = client.delete("/items/1")

    assert response.status_code == 204
    assert response.content == b""

    response = client.get("/items/1")
    assert response.status_code == 404


def test_duplicate_item_name(client):
    response = client.post(
        "/items",
        json={
            "name": "Masala Dosa",
            "price": 15.95
        }
    )

    assert response.status_code == 409


def test_invalid_item_price(client):
    response = client.post(
        "/items",
        json={
            "name": "Invalid Dosa",
            "price": -5.00
        }
    )

    assert response.status_code == 422


def test_item_not_found(client):
    response = client.get("/items/99999")

    assert response.status_code == 404


def test_update_missing_item(client):
    response = client.put(
        "/items/99999",
        json={
            "name": "Missing Dosa",
            "price": 10.95
        }
    )

    assert response.status_code == 404


def test_delete_missing_item(client):
    response = client.delete("/items/99999")

    assert response.status_code == 404


# Order endpoint tests
def test_create_order(client):
    response = client.post(
        "/orders",
        json=sample_order()
    )

    assert response.status_code == 201
    assert response.json()["customer_id"] == 1
    assert response.json()["item_ids"] == [1, 2]
    assert response.json()["id"] > 0


def test_get_order(client):
    created = client.post(
        "/orders",
        json=sample_order()
    )

    assert created.status_code == 201
    order_id = created.json()["id"]

    response = client.get(f"/orders/{order_id}")

    assert response.status_code == 200
    assert response.json()["customer_id"] == 1
    assert response.json()["notes"] == "Extra spicy"
    assert response.json()["item_ids"] == [1, 2]


def test_update_order(client):
    created = client.post(
        "/orders",
        json=sample_order()
    )

    assert created.status_code == 201
    order_id = created.json()["id"]

    updated_order = {
        "customer_id": 1,
        "timestamp": 1702219784,
        "notes": "Less spicy",
        "item_ids": [1, 1, 2]
    }

    response = client.put(
        f"/orders/{order_id}",
        json=updated_order
    )

    assert response.status_code == 200
    assert response.json()["notes"] == "Less spicy"
    assert response.json()["item_ids"] == [1, 1, 2]

    response = client.get(f"/orders/{order_id}")
    assert response.json()["item_ids"] == [1, 1, 2]


def test_delete_order(client):
    created = client.post(
        "/orders",
        json=sample_order()
    )

    assert created.status_code == 201
    order_id = created.json()["id"]

    response = client.delete(f"/orders/{order_id}")

    assert response.status_code == 204
    assert response.content == b""

    response = client.get(f"/orders/{order_id}")
    assert response.status_code == 404

    # Verify cascade deletion.
    with closing(main.get_connection()) as conn:
        count = conn.execute(
            """
            SELECT COUNT(*)
            FROM order_items
            WHERE order_id = ?
            """,
            (order_id,)
        ).fetchone()[0]

    assert count == 0


def test_order_invalid_customer(client):
    order = sample_order()
    order["customer_id"] = 99999

    response = client.post("/orders", json=order)

    assert response.status_code == 404


def test_order_invalid_item(client):
    order = sample_order()
    order["item_ids"] = [1, 99999]

    response = client.post("/orders", json=order)

    assert response.status_code == 404

    # Verify that no incomplete order was saved.
    with closing(main.get_connection()) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM orders"
        ).fetchone()[0]

    assert count == 0


def test_empty_order(client):
    order = sample_order()
    order["item_ids"] = []

    response = client.post("/orders", json=order)

    assert response.status_code == 422


def test_order_not_found(client):
    response = client.get("/orders/99999")

    assert response.status_code == 404


def test_update_missing_order(client):
    response = client.put(
        "/orders/99999",
        json=sample_order()
    )

    assert response.status_code == 404


def test_delete_missing_order(client):
    response = client.delete("/orders/99999")

    assert response.status_code == 404


def test_invalid_order_update(client):
    created = client.post(
        "/orders",
        json=sample_order()
    )

    assert created.status_code == 201
    order_id = created.json()["id"]

    invalid_order = sample_order()
    invalid_order["notes"] = "Invalid update"
    invalid_order["item_ids"] = [99999]

    response = client.put(
        f"/orders/{order_id}",
        json=invalid_order
    )

    assert response.status_code == 404

    # Verify that the original order remains unchanged.
    response = client.get(f"/orders/{order_id}")

    assert response.status_code == 200
    assert response.json()["notes"] == "Extra spicy"
    assert response.json()["item_ids"] == [1, 2]


# Foreign key constraint tests
def test_delete_customer_with_orders(client):
    response = client.post(
        "/orders",
        json=sample_order()
    )

    assert response.status_code == 201

    response = client.delete("/customers/1")

    assert response.status_code == 409


def test_delete_item_with_orders(client):
    response = client.post(
        "/orders",
        json=sample_order()
    )

    assert response.status_code == 201

    response = client.delete("/items/1")

    assert response.status_code == 409


def test_database_foreign_keys(client):
    response = client.post(
        "/orders",
        json=sample_order()
    )

    assert response.status_code == 201

    with closing(main.get_connection()) as conn:
        enabled = conn.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        violations = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

    assert enabled == 1
    assert violations == []
