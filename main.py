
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
