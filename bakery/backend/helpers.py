from __future__ import annotations

from datetime import date, timedelta
from bakery.backend.entities import User
from bakery.backend.repository import DB
from bakery.backend.exceptions import (
    BusinessError,
)

# ==========================================================
# HELPERS
# ==========================================================


CURRENT_USER = User("admin", "Gerente")


def find_product(name):
    for product in DB.products.values():
        if product.name.lower() == name.lower():
            return product
    raise BusinessError(f"Produto '{name}' não encontrado")


def find_customer(name):
    for customer in DB.customers.values():
        if customer.name.lower() == name.lower():
            return customer
    raise BusinessError(f"Cliente '{name}' não encontrado")


# ==========================================================
# REPORTS
# ==========================================================


def low_stock_products():
    return [product for product in DB.products.values() if product.stock < product.minimum_stock]


def expiring_batches(days=3):
    limit = date.today() + timedelta(days=days)
    return [batch for batch in DB.batches if date.today() <= batch.expiration_date <= limit]
