from guara.abstract_transaction import AbstractTransaction
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
from bakery.backend.entities import Product, Customer, CashRegister, Batch, Sale, User, SaleItem
from bakery.backend.repository import DB
from bakery.backend.exceptions import (
    BusinessError,
    CashAlreadyClosed,
    DuplicateProduct,
    InsufficientStock,
    PermissionDenied,
    ProductExpired,
    CashAlreadyOpen,
    ProductNotFound,
)
from bakery.backend.helpers import find_product

# ==========================================================
# PRE-CONDITIONS
# ==========================================================


class HasRegistredProduct(AbstractTransaction):
    """
    name: str
    """

    def do(self, name):
        for product in DB.products.values():
            if product.name.lower() == name.lower():
                return
        raise ProductNotFound("Produto não encontrado")


class HasProductInStock(AbstractTransaction):
    """
    name: str
    """

    def do(self, name, quantity=1):
        for product in DB.products.values():
            if product.name.lower() == name.lower():
                if product.stock >= quantity:
                    return
        raise InsufficientStock("Estoque insuficiente")


class HasNotRegistredProduct(AbstractTransaction):
    def do(self, name):
        for product in DB.products.values():
            if product.name.lower() == name.lower():
                raise DuplicateProduct("Produto já cadastrado")


class HasNotCustomer(AbstractTransaction):
    def do(self, name, phone):
        for customer in DB.customers.values():
            if customer.name.lower() == name.lower() and customer.phone == phone:
                raise DuplicateProduct("Cliente já cadastrado")


class HasNotOpenCash(AbstractTransaction):
    def do(self):
        if DB.cash_register and DB.cash_register.closed_at is None:
            raise CashAlreadyOpen("Já existe um caixa aberto")


class HasOpenCash(AbstractTransaction):
    def do(self):
        if DB.cash_register and DB.cash_register.closed_at is None:
            return
        raise CashAlreadyClosed("Nenhum caixa aberto")


class HasStock(AbstractTransaction):
    def do(self, product_name, quantity):
        product = find_product(product_name)
        if product.stock < quantity:
            raise InsufficientStock("Estoque insuficiente")


class IsProductInValidExpirationDate(AbstractTransaction):
    def do(self, product_name, customer_name=None, discount=0, payments=None, delivery=None):
        product = find_product(product_name)
        expired_batches = [
            batch
            for batch in DB.batches
            if batch.product_id == product.id and batch.expiration_date < date.today()
        ]
        if expired_batches:
            raise ProductExpired("Produto vencido")


class IsOpenCashRegister(AbstractTransaction):
    def __init__(self, user: User, initial_value):
        self.user = user
        self.initial_value = initial_value

    def do(self):
        if DB.cash_register and DB.cash_register.closed_at is None:
            raise CashAlreadyOpen("Já existe um caixa aberto")


class HasManagerAccess(AbstractTransaction):
    def do(self, user):
        if user.role != "Gerente":
            raise PermissionDenied("Acesso negado")
