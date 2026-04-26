from typing import List

from guara.abstract_transaction import AbstractTransaction
from bakery.backend.entities import Product,  Sale, User, SaleItem
from bakery.backend.exceptions import BusinessError
from bakery.backend.repository import DB
from bakery.backend.utils import get_total_sales

# ==========================================================
# TRANSACTIONS
# ==========================================================


class AreValidValuesToRegistreProduct(AbstractTransaction):
    def do(self, price=0, minimum_stock=0):
        assert price > 0, "Preço tem que ser acima de R$ 0.00"
        assert minimum_stock > 0, "Estoque mínimo precisa ser acima de 0"
        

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
        DB.update_product(product)
        return True


class AddStock(AbstractTransaction):
    def do(self, product_name, quantity):
        product = DB.get_product_by_name(product_name)
        product.stock += quantity
        DB.update_product(product)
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

        return sale


class OpenCashRegister(AbstractTransaction):
    def do(self, user: User, initial_value):
        DB.open_cash_register(initial_value)
        return DB.get_cash_register()


class WithdrawCash(AbstractTransaction):
    def do(self, amount):
        return DB.add_withdrawal(amount).withdrawal


class CloseCashRegister(AbstractTransaction):
    def do(self):
        DB.close_cash_register()
        total_sales = get_total_sales()
        return {
            "total_sales": total_sales,
            "withdrawals": sum(DB.list_withdrawls()),
        }


class AuthenticateUser(AbstractTransaction):
    def do(self, username, secret) -> User:
        user = DB.users.get(username)
        if not user or user.secret != secret:
            raise BusinessError("Credenciais inválidas")
        user.logged_in = True
        return user


class Session:
    current_user: User | None = None


LOGIN_SESSION = Session()
