
import sqlite3
from contextlib import closing

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

from init_db import get_connection


app = FastAPI(
    title="Dosa Restaurant API",
    description="REST API for managing restaurant customers and orders.",
    version="1.0.0"
)


# Customer models
class Customer(BaseModel):
    name: str = Field(min_length=1)
    phone: str = Field(pattern=r"^[0-9]{3}-[0-9]{3}-[0-9]{4}$")


class CustomerResponse(Customer):
    id: int


# Item models
class Item(BaseModel):
    name: str = Field(min_length=1)
    price: float = Field(ge=0, allow_inf_nan=False)


class ItemResponse(Item):
    id: int


# Order models
class Order(BaseModel):
    customer_id: int = Field(gt=0)
    timestamp: int = Field(ge=0)
    notes: str | None = None
    item_ids: list[int] = Field(min_length=1)


class OrderResponse(Order):
    id: int


# Home endpoint
@app.get("/")
def home():
    """Display the API welcome message."""
    return {"message": "Welcome to the Dosa Restaurant API"}


# Customer endpoints
@app.post(
    "/customers",
    response_model=CustomerResponse,
    status_code=201
)
def create_customer(customer: Customer):
    """Create a new customer."""
    with closing(get_connection()) as conn:
        try:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO customers (name, phone)
                    VALUES (?, ?)
                    """,
                    (customer.name, customer.phone)
                )

                customer_id = cursor.lastrowid

        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="Phone number already exists."
            ) from error

    return {
        "id": customer_id,
        "name": customer.name,
        "phone": customer.phone
    }


@app.get(
    "/customers/{customer_id}",
    response_model=CustomerResponse
)
def get_customer(customer_id: int):
    """Retrieve a customer by ID."""
    with closing(get_connection()) as conn:
        customer = conn.execute(
            """
            SELECT id, name, phone
            FROM customers
            WHERE id = ?
            """,
            (customer_id,)
        ).fetchone()

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found."
        )

    return {
        "id": customer[0],
        "name": customer[1],
        "phone": customer[2]
    }


@app.put(
    "/customers/{customer_id}",
    response_model=CustomerResponse
)
def update_customer(customer_id: int, customer: Customer):
    """Update an existing customer."""
    with closing(get_connection()) as conn:
        try:
            with conn:
                cursor = conn.execute(
                    """
                    UPDATE customers
                    SET name = ?, phone = ?
                    WHERE id = ?
                    """,
                    (
                        customer.name,
                        customer.phone,
                        customer_id
                    )
                )

                if cursor.rowcount == 0:
                    raise HTTPException(
                        status_code=404,
                        detail="Customer not found."
                    )

        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="Phone number already exists."
            ) from error

    return {
        "id": customer_id,
        "name": customer.name,
        "phone": customer.phone
    }


@app.delete(
    "/customers/{customer_id}",
    status_code=204
)
def delete_customer(customer_id: int):
    """Delete a customer by ID."""
    with closing(get_connection()) as conn:
        try:
            with conn:
                cursor = conn.execute(
                    "DELETE FROM customers WHERE id = ?",
                    (customer_id,)
                )

                if cursor.rowcount == 0:
                    raise HTTPException(
                        status_code=404,
                        detail="Customer not found."
                    )

        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="Cannot delete a customer with existing orders."
            ) from error

    return Response(status_code=204)


# Item endpoints
@app.post(
    "/items",
    response_model=ItemResponse,
    status_code=201
)
def create_item(item: Item):
    """Create a new menu item."""
    with closing(get_connection()) as conn:
        try:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO items (name, price)
                    VALUES (?, ?)
                    """,
                    (item.name, item.price)
                )

                item_id = cursor.lastrowid

        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="Item name already exists."
            ) from error

    return {
        "id": item_id,
        "name": item.name,
        "price": item.price
    }


@app.get(
    "/items/{item_id}",
    response_model=ItemResponse
)
def get_item(item_id: int):
    """Retrieve a menu item by ID."""
    with closing(get_connection()) as conn:
        item = conn.execute(
            """
            SELECT id, name, price
            FROM items
            WHERE id = ?
            """,
            (item_id,)
        ).fetchone()

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Item not found."
        )

    return {
        "id": item[0],
        "name": item[1],
        "price": item[2]
    }


@app.put(
    "/items/{item_id}",
    response_model=ItemResponse
)
def update_item(item_id: int, item: Item):
    """Update an existing menu item."""
    with closing(get_connection()) as conn:
        try:
            with conn:
                cursor = conn.execute(
                    """
                    UPDATE items
                    SET name = ?, price = ?
                    WHERE id = ?
                    """,
                    (item.name, item.price, item_id)
                )

                if cursor.rowcount == 0:
                    raise HTTPException(
                        status_code=404,
                        detail="Item not found."
                    )

        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="Item name already exists."
            ) from error

    return {
        "id": item_id,
        "name": item.name,
        "price": item.price
    }


@app.delete(
    "/items/{item_id}",
    status_code=204
)
def delete_item(item_id: int):
    """Delete a menu item by ID."""
    with closing(get_connection()) as conn:
        try:
            with conn:
                cursor = conn.execute(
                    "DELETE FROM items WHERE id = ?",
                    (item_id,)
                )

                if cursor.rowcount == 0:
                    raise HTTPException(
                        status_code=404,
                        detail="Item not found."
                    )

        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="Cannot delete an item used in existing orders."
            ) from error

    return Response(status_code=204)


# Order helper functions
def validate_order(conn, order):
    """Check that the customer and menu items exist."""
    customer = conn.execute(
        "SELECT id FROM customers WHERE id = ?",
        (order.customer_id,)
    ).fetchone()

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found."
        )

    for item_id in order.item_ids:
        item = conn.execute(
            "SELECT id FROM items WHERE id = ?",
            (item_id,)
        ).fetchone()

        if item is None:
            raise HTTPException(
                status_code=404,
                detail=f"Item {item_id} not found."
            )


def insert_order_items(conn, order_id, item_ids):
    """Insert the menu items associated with an order."""
    for item_id in item_ids:
        conn.execute(
            """
            INSERT INTO order_items (order_id, item_id)
            VALUES (?, ?)
            """,
            (order_id, item_id)
        )


# Order endpoints
@app.post(
    "/orders",
    response_model=OrderResponse,
    status_code=201
)
def create_order(order: Order):
    """Create a new restaurant order."""
    with closing(get_connection()) as conn:
        try:
            with conn:
                conn.execute("BEGIN")
                validate_order(conn, order)

                cursor = conn.execute(
                    """
                    INSERT INTO orders (
                        customer_id, timestamp, notes
                    )
                    VALUES (?, ?, ?)
                    """,
                    (
                        order.customer_id,
                        order.timestamp,
                        order.notes
                    )
                )

                order_id = cursor.lastrowid

                insert_order_items(
                    conn,
                    order_id,
                    order.item_ids
                )

        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="Order violates a database constraint."
            ) from error

    return {
        "id": order_id,
        "customer_id": order.customer_id,
        "timestamp": order.timestamp,
        "notes": order.notes,
        "item_ids": order.item_ids
    }


@app.get(
    "/orders/{order_id}",
    response_model=OrderResponse
)
def get_order(order_id: int):
    """Retrieve an order and its menu items."""
    with closing(get_connection()) as conn:
        with conn:
            conn.execute("BEGIN")

            order = conn.execute(
                """
                SELECT id, customer_id, timestamp, notes
                FROM orders
                WHERE id = ?
                """,
                (order_id,)
            ).fetchone()

            if order is None:
                raise HTTPException(
                    status_code=404,
                    detail="Order not found."
                )

            items = conn.execute(
                """
                SELECT item_id
                FROM order_items
                WHERE order_id = ?
                ORDER BY id
                """,
                (order_id,)
            ).fetchall()

    return {
        "id": order[0],
        "customer_id": order[1],
        "timestamp": order[2],
        "notes": order[3],
        "item_ids": [item[0] for item in items]
    }


@app.put(
    "/orders/{order_id}",
    response_model=OrderResponse
)
def update_order(order_id: int, order: Order):
    """Update an existing restaurant order."""
    with closing(get_connection()) as conn:
        try:
            with conn:
                conn.execute("BEGIN")

                existing_order = conn.execute(
                    "SELECT id FROM orders WHERE id = ?",
                    (order_id,)
                ).fetchone()

                if existing_order is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Order not found."
                    )

                validate_order(conn, order)

                conn.execute(
                    """
                    UPDATE orders
                    SET customer_id = ?,
                        timestamp = ?,
                        notes = ?
                    WHERE id = ?
                    """,
                    (
                        order.customer_id,
                        order.timestamp,
                        order.notes,
                        order_id
                    )
                )

                conn.execute(
                    "DELETE FROM order_items WHERE order_id = ?",
                    (order_id,)
                )

                insert_order_items(
                    conn,
                    order_id,
                    order.item_ids
                )

        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="Order violates a database constraint."
            ) from error

    return {
        "id": order_id,
        "customer_id": order.customer_id,
        "timestamp": order.timestamp,
        "notes": order.notes,
        "item_ids": order.item_ids
    }


@app.delete(
    "/orders/{order_id}",
    status_code=204
)
def delete_order(order_id: int):
    """Delete an order and its associated menu items."""
    with closing(get_connection()) as conn:
        try:
            with conn:
                cursor = conn.execute(
                    "DELETE FROM orders WHERE id = ?",
                    (order_id,)
                )

                if cursor.rowcount == 0:
                    raise HTTPException(
                        status_code=404,
                        detail="Order not found."
                    )

        except sqlite3.IntegrityError as error:
            raise HTTPException(
                status_code=409,
                detail="Order cannot be deleted."
            ) from error

    return Response(status_code=204)
