from guara.abstract_transaction import AbstractTransaction
from datetime import datetime
from bakery.entities import Product, Customer, CashRegister, Batch, Sale, User, SaleItem
from bakery.repository import DB
from bakery.helpers import find_customer, find_product


# ==========================================================
# TRANSACTIONS
# ==========================================================


class CreateProduct(AbstractTransaction):
    def do(self, name, category, price, minimum_stock, expiration, sold_by_weight=False):
        product = Product(
            id=DB.product_sequence,
            name=name,
            category=category,
            price=price,
            minimum_stock=minimum_stock,
            sold_by_weight=sold_by_weight,
            expiration_date=expiration,
            stock=minimum_stock,
        )
        DB.products[product.id] = product
        DB.product_sequence += 1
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
        return product.stock


class RegisterBatch(AbstractTransaction):
    def do(self, product_name, quantity, expiration_date):
        product = find_product(product_name)
        batch = Batch(
            product_id=product.id,
            quantity=quantity,
            expiration_date=expiration_date,
        )
        DB.batches.append(batch)
        product.stock += quantity
        return batch


class RegisterCustomer(AbstractTransaction):
    def do(self, name, phone):
        customer = Customer(
            id=DB.customer_sequence,
            name=name,
            phone=phone,
        )
        DB.customers[customer.id] = customer
        DB.customer_sequence += 1
        return customer


class RegisterSale(AbstractTransaction):
    def do(self,items, customer_name=None, discount=0, payments=None, delivery=None):
        sale_items = []

        for product_name, quantity in items:
            product = find_product(product_name)
            product.stock -= quantity
            sale_items.append(SaleItem(product.id, quantity, product.price))

        customer_id = None
        if customer_name:
            customer_id = find_customer(customer_name).id

        sale = Sale(
            id=DB.sale_sequence,
            items=sale_items,
            customer_id=customer_id,
            discount_percent=discount,
            payments=payments,
            delivery_address=delivery,
        )

        DB.sales[sale.id] = sale
        DB.sale_sequence += 1
        return sale


class OpenCashRegister(AbstractTransaction):
    def do(self, user: User, initial_value):
        DB.cash_register = CashRegister(
            opened_by=user.username,
            initial_value=initial_value,
        )
        return DB.cash_register


class WithdrawCash(AbstractTransaction):
    def do(self, amount):
        DB.cash_register.withdrawals.append(amount)
        return DB.cash_register.withdrawals


class CloseCashRegister(AbstractTransaction):
    def do(self):
        DB.cash_register.closed_at = datetime.now()
        total_sales = sum(sale.total for sale in DB.sales.values())
        return {
            "total_sales": total_sales,
            "withdrawals": sum(DB.cash_register.withdrawals),
        }
