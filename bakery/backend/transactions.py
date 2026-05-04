from surprise import dump
from typing import List
from guara.abstract_transaction import AbstractTransaction
from bakery.backend.entities import Product, Sale, User, SaleItem
from bakery.backend.exceptions import BusinessError
from bakery.backend.repository import DB
from bakery.backend.utils import get_total_sales

# ==========================================================
# TRANSACTIONS
# ==========================================================


class CreateUser(AbstractTransaction):
    def do(self, name, secret, role):
        user = User(
            id=len(DB.list_users()) + 1,
            name=name,
            secret=secret,
            role=role,
        )
        DB.add_user(user)
        return DB.get_user_by_name(name)

class CreateProduct(AbstractTransaction):
    def do(self, name, price, minimum_stock, sold_by_weight=False):
        product = Product(
            id=len(DB.list_products()) + 1,
            name=name,
            price=price,
            minimum_stock=minimum_stock,
            sold_by_weight=sold_by_weight,
        )
        DB.add_product(product)
        return True


class UpdateProductPrice(AbstractTransaction):
    def do(self, name, price):
        product = DB.get_product_by_name(name)
        product.price = price
        return DB.update_product(product)


class AddStock(AbstractTransaction):
    def do(self, product_name, quantity):
        product = DB.get_product_by_name(product_name)
        product.stock += quantity
        product = DB.update_product(product)
        return product.stock


class RegisterBatch(AbstractTransaction):
    def do(self, product_name, quantity, expiration_date):
        product = DB.get_product_by_name(product_name)
        product.stock += quantity
        batch = DB.add_batch(product.id, quantity, expiration_date)
        DB.update_product(product)
        return batch


class RegisterCustomer(AbstractTransaction):
    def do(self, name, phone):
        return DB.add_customer(name, phone)


class RegisterSale(AbstractTransaction):
    def do(self, items, customer_name=None, discount=0, payments=None, delivery=None):
        sale_items: List[SaleItem] = []

        for product_name, quantity in items:
            product = DB.get_product_by_name(product_name)
            sale_items.append(
                SaleItem(
                    len(DB._list_sale_items()) + 1,
                    len(DB.list_sales()) + 1,
                    product.id,
                    quantity,
                    product.price,
                )
            )

        customer_id = None
        if customer_name:
            customer_id = DB.get_customer_by_name(customer_name).id

        sale = Sale(
            id=len(DB.list_sales()) + 1,
            items=sale_items,
            customer_id=customer_id,
            discount_percent=discount,
            payments=payments,
            delivery_address=delivery,
        )

        DB.add_sale(sale)
        for product_name, quantity in items:
            product = DB.get_product_by_name(product_name)
            product.stock -= quantity
            DB.update_product(product)

        if customer_id:
            for item in sale_items:
                rating = DB.get_rating(customer_id, item.product_id)
                if rating:
                    DB.update_rating(customer_id, item.product_id)
                    continue
                DB.add_rating(customer_id, item.product_id)
        return sale

    def undo(self):
        pass


class RecommendProduct(AbstractTransaction):
    def do(self, items, customer=None):
        if customer:
            top_n=2
            _, model = dump.load('./surprise_model.dump')
            scores = []
            for product in DB.list_products():
                pred = model.predict(customer, product.id)
                scores.append((product, pred.est))

            scores.sort(key=lambda x: x[1], reverse=True)
            return scores[:top_n][1][0].name


class UpdateProductRating(AbstractTransaction):
    def do(self, items, customer_name=None):
        customer_id = None
        if customer_name:
            customer_id = DB.get_customer_by_name(customer_name).id
        else:
            return True

        item = {
            "product_id": None,
            "customer_id": None,
        }

        sale_items = []

        for product_name in items:
            product = DB.get_product_by_name(product_name)
            sale_items.append(
                {
                    "product_id": product.id,
                    "customer_id": customer_id,
                }
            )

        for item in sale_items:
            customer_id = item["customer_id"]
            product_id = item["product_id"]
            rating = DB.get_rating(customer_id, product_id)
            if rating:
                DB.update_rating(customer_id, product_id)
                continue
            DB.add_rating(customer_id, product_id)
        return True

class OpenCashRegister(AbstractTransaction):
    def do(self, initial_value):
        return DB.open_cash_register(initial_value)


class WithdrawCash(AbstractTransaction):
    def do(self, amount):
        return DB.add_withdrawal(amount).withdrawal


class CloseCashRegister(AbstractTransaction):
    def do(self):
        DB.close_cash_register()
        total_sales = get_total_sales()
        return {
            "total_sales": total_sales,
            "withdrawals": sum(DB.list_withdrawals()),
        }


class AuthenticateUser(AbstractTransaction):
    def do(self, username, secret) -> User:
        user = DB.get_user_by_name(username)
        if not user or user.secret != secret:
            raise BusinessError("Credenciais inválidas")
        # saves session locally
        with open("session", "w") as f:
            # TODO save a token based on user data
            f.write(username)
        user.logged_in = True
        user = DB.update_user_by_name(user)
        return user

class ListProducts(AbstractTransaction):
    def do(self):
        return DB.list_products()

class ListUsers(AbstractTransaction):
    def do(self):
        return DB.list_users()

class ListCustomers(AbstractTransaction):
    def do(self):
        return DB.list_customers()


class ListSales(AbstractTransaction):
    def do(self):
        return DB.list_sales()


# Other
class UserSession:
    current_user: User | None = None
    def __init__(self):
        with open("session", "r") as f:
            username = f.read()
            user = DB.get_user_by_name(username)
            if user and user.logged_in:
                UserSession.current_user = user

