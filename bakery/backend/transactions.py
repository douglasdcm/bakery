from guara.abstract_transaction import AbstractTransaction
from datetime import datetime
from bakery.backend.entities import Product, Customer, Batch, Sale, User, SaleItem
from bakery.backend.exceptions import BusinessError
from bakery.backend.repository import Repository, DB
from bakery.backend.helpers import find_customer, find_product
from bakery.backend.utils import get_total_sales

# ==========================================================
# TRANSACTIONS
# ==========================================================


class CreateProduct(AbstractTransaction):
    def do(self, name, category, price, minimum_stock, sold_by_weight=False):
        product = Product(
            id=len(DB.get_repository().list_products())+1,
            name=name,
            category=category,
            price=price,
            minimum_stock=minimum_stock,
            sold_by_weight=sold_by_weight,
            stock=minimum_stock,
        )
        DB.get_repository().add_product(product)
        return True


class UpdateProductPrice(AbstractTransaction):
    def do(self, name, price):
        product = find_product(name)
        product.price = price
        return True


class AddStock(AbstractTransaction):
    def do(self, product_name, quantity):
        product = find_product(product_name)
        product.stock += quantity
        DB.get_repository().update_product(product)
        return product.stock


class RegisterBatch(AbstractTransaction):
    def do(self, product_name, quantity, expiration_date):
        product = find_product(product_name)
        batch = Batch(
            product_id=product.id,
            quantity=quantity,
            expiration_date=expiration_date,
        )
        DB.get_repository().add_batch(quantity, expiration_date)
        product.stock += quantity
        return batch


class RegisterCustomer(AbstractTransaction):
    def do(self, name, phone):
        customer = Customer(
            id=DB.get_repository().customer_sequence,
            name=name,
            phone=phone,
        )
        DB.get_repository().customers[customer.id] = customer
        DB.get_repository().customer_sequence += 1
        return customer


class RegisterSale(AbstractTransaction):
    def do(self, items, customer_name=None, discount=0, payments=None, delivery=None):
        sale_items = []

        for product_name, quantity in items:
            product = find_product(product_name)
            product.stock -= quantity
            sale_items.append(SaleItem(product.id, quantity, product.price))

        customer_id = None
        if customer_name:
            customer_id = find_customer(customer_name).id

        sale = Sale(
            id=len(DB.get_repository().list_sales())+1,
            items=sale_items,
            customer_id=customer_id,
            discount_percent=discount,
            payments=payments,
            delivery_address=delivery,
        )

        DB.get_repository().add_sale(len(sale_items), customer_id, delivery)
        return sale


class OpenCashRegister(AbstractTransaction):
    def do(self, user: User, initial_value):
        DB.get_repository().open_cash(initial_value)
        return DB.get_repository().get_cash()


class WithdrawCash(AbstractTransaction):
    def do(self, amount):
        DB.get_repository().get_cash().withdrawals.append(amount)
        return DB.get_repository().get_cash().withdrawals


class CloseCashRegister(AbstractTransaction):
    def do(self):
        DB.get_repository().get_cash().closed_at = datetime.now()
        total_sales = get_total_sales()
        return {
            "total_sales": total_sales,
            "withdrawals": sum(DB.get_repository().get_cash().withdrawals),
        }

class AuthenticateUser(AbstractTransaction):
    def do(self, username, secret) -> User:
        user = DB.get_repository().users.get(username)
        if not user or user.secret != secret:
            raise BusinessError("Credenciais inválidas")
        user.logged_in = True
        return user

class Session:
    current_user: User | None = None

LOGIN_SESSION = Session()