from __future__ import annotations

from datetime import date, timedelta

from guara.transaction import IAssertion

from bakery.backend.repository import DB

# ==========================================================
# ASSERTIONS
# ==========================================================


class IsGreatherThanOrEqualTo(IAssertion):
    def asserts(self, actual, expected):
        return actual >= expected


# ==========================================================
# REPORTS
# ==========================================================


def low_stock_products():
    return [product for product in DB.list_products() if product.stock < product.minimum_stock]


def expiring_batches(days=3):
    limit = date.today() + timedelta(days=days)
    return [batch for batch in DB.list_batches() if date.today() <= batch.expiration_date <= limit]
