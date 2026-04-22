from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
from bakery.backend.entities import Product, Customer, CashRegister, Batch, Sale, User, SaleItem

# ==========================================================
# DATABASE
# ==========================================================


class Database:
    def __init__(self):
        self.products: Dict[int, Product] = {}
        self.customers: Dict[int, Customer] = {}
        self.sales: Dict[int, Sale] = {}
        self.batches: List[Batch] = []
        self.cash_register: Optional[CashRegister] = None

        self.product_sequence = 1
        self.customer_sequence = 1
        self.sale_sequence = 1


DB = Database()
