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
from bakery.helpers import find_customer, find_product

# ==========================================================
# TRANSACTIONS
# ==========================================================


class Transaction:
    def execute(self):
        self.validate()
        return self.process()

    def validate(self):
        pass

    def process(self):
        raise NotImplementedError


class CreateProduct(Transaction):
    def __init__(self, name, category, price, minimum_stock, sold_by_weight=False):
        self.name = name
        self.category = category
        self.price = price
        self.minimum_stock = minimum_stock
        self.sold_by_weight = sold_by_weight

    def validate(self):
        for product in DB.products.values():
            if product.name.lower() == self.name.lower():
                raise DuplicateProduct("Produto já cadastrado")

    def process(self):
        product = Product(
            id=DB.product_sequence,
            name=self.name,
            category=self.category,
            price=self.price,
            minimum_stock=self.minimum_stock,
            sold_by_weight=self.sold_by_weight,
        )
        DB.products[product.id] = product
        DB.product_sequence += 1
        return product


class UpdateProductPrice(Transaction):
    def __init__(self, product_name, new_price, user: User):
        self.product_name = product_name
        self.new_price = new_price
        self.user = user

    def validate(self):
        if self.user.role != "Gerente":
            raise PermissionDenied("Acesso negado")

    def process(self):
        product = find_product(self.product_name)
        product.price = self.new_price
        return product


class AddStock(Transaction):
    def __init__(self, product_name, quantity):
        self.product_name = product_name
        self.quantity = quantity

    def process(self):
        product = find_product(self.product_name)
        product.stock += self.quantity
        return product.stock


class RegisterBatch(Transaction):
    def __init__(self, product_name, quantity, expiration_date):
        self.product_name = product_name
        self.quantity = quantity
        self.expiration_date = expiration_date

    def process(self):
        product = find_product(self.product_name)
        batch = Batch(
            product_id=product.id,
            quantity=self.quantity,
            expiration_date=self.expiration_date,
        )
        DB.batches.append(batch)
        product.stock += self.quantity
        return batch


class RegisterCustomer(Transaction):
    def __init__(self, name, phone):
        self.name = name
        self.phone = phone

    def process(self):
        customer = Customer(
            id=DB.customer_sequence,
            name=self.name,
            phone=self.phone,
        )
        DB.customers[customer.id] = customer
        DB.customer_sequence += 1
        return customer


class RegisterSale(Transaction):
    def __init__(self, items, customer_name=None, discount=0, payments=None, delivery=None):
        self.items = items
        self.customer_name = customer_name
        self.discount = discount
        self.payments = payments or {}
        self.delivery = delivery

    def validate(self):
        for product_name, quantity in self.items:
            product = find_product(product_name)

            if product.stock < quantity:
                raise InsufficientStock("Estoque insuficiente")

            expired_batches = [
                batch
                for batch in DB.batches
                if batch.product_id == product.id and batch.expiration_date < date.today()
            ]
            if expired_batches:
                raise ProductExpired("Produto vencido")

    def process(self):
        sale_items = []

        for product_name, quantity in self.items:
            product = find_product(product_name)
            product.stock -= quantity
            sale_items.append(SaleItem(product.id, quantity, product.price))

        customer_id = None
        if self.customer_name:
            customer_id = find_customer(self.customer_name).id

        sale = Sale(
            id=DB.sale_sequence,
            items=sale_items,
            customer_id=customer_id,
            discount_percent=self.discount,
            payments=self.payments,
            delivery_address=self.delivery,
        )

        DB.sales[sale.id] = sale
        DB.sale_sequence += 1
        return sale


class OpenCashRegister(Transaction):
    def __init__(self, user: User, initial_value):
        self.user = user
        self.initial_value = initial_value

    def validate(self):
        if DB.cash_register and DB.cash_register.closed_at is None:
            raise CashAlreadyOpen("Já existe um caixa aberto")

    def process(self):
        DB.cash_register = CashRegister(
            opened_by=self.user.username,
            initial_value=self.initial_value,
        )
        return DB.cash_register


class WithdrawCash(Transaction):
    def __init__(self, amount):
        self.amount = amount

    def process(self):
        DB.cash_register.withdrawals.append(self.amount)
        return DB.cash_register.withdrawals


class CloseCashRegister(Transaction):
    def __init__(self, user: User):
        self.user = user

    def validate(self):
        if self.user.role != "Gerente":
            raise PermissionDenied("Acesso negado")

    def process(self):
        DB.cash_register.closed_at = datetime.now()
        total_sales = sum(sale.total for sale in DB.sales.values())
        return {
            "total_sales": total_sales,
            "withdrawals": sum(DB.cash_register.withdrawals),
        }
