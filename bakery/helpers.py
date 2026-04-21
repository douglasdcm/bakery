from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
from bakery.entities import Product, Customer, CashRegister, Batch, Sale, User, SaleItem
from bakery.repository import DB
from bakery.exceptions import (
    BusinessError,
    DuplicateProduct,
    InsufficientStock,
    PermissionDenied,
    ProductExpired,
    CashAlreadyOpen,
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
