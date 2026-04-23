from __future__ import annotations

from datetime import date, timedelta
from bakery.backend.repository import DB, Repository
from bakery.backend.exceptions import (
    BusinessError,
)

# ==========================================================
# HELPERS
# ==========================================================




def find_product(name):
    result = DB.get_repository().get_product_by_name(name)
    if not result:
        raise BusinessError(f"Produto '{name}' não encontrado")
    return result

def find_customer(name):
    result =  DB.get_repository().get_customer_by_name(name)
    if not result:
        raise BusinessError(f"Cliente '{name}' não encontrado")
    return result


def find_user(name):
    result = DB.get_repository().get_user_by_name(name)
    if not result:
        raise BusinessError(f"Usuário '{name}' não encontrado")
    return result

# ==========================================================
# REPORTS
# ==========================================================


def low_stock_products():
    return [product for product in DB.get_repository().list_products() if product.stock < product.minimum_stock]


def expiring_batches(days=3):
    limit = date.today() + timedelta(days=days)
    return [batch for batch in DB.get_repository().list_batches() if date.today() <= batch.expiration_date <= limit]
