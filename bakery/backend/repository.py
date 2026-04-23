from sqlalchemy.orm import Session
from bakery.backend.database import SessionLocal
from bakery.backend.entities import Product
from bakery.backend.models import (
    BatchModel, ProductModel, CustomerModel, UserModel,
    SaleModel, CashRegisterModel
)


class Repository:
    reposity = None

    def __init__(self):
        self.session: Session = SessionLocal()

    def get_repository(self):
        try:
            self.session.is_active
            Repository.reposity = self
        except Exception:
            self.reposity = Repository()
        return self.reposity

    def _safe_commit(self):
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        finally:
            self.session.close()
            self.session = None

    # =========================
    # PRODUCTS
    # =========================

    def add_product(self, product):
        model = ProductModel(
            name=product.name,
            category=product.category,
            price=product.price,
            minimum_stock=product.minimum_stock,
            sold_by_weight=product.sold_by_weight,
        )
        self.session.add(model)
        self._safe_commit()
        return model

    def update_product(self, product: Product):
        product_ = (
            self.session
            .query(ProductModel)
            .filter_by(name=product.name)
            .first()
        )

        if not product_:
            raise Exception("Produto não encontrado")

        product_.name=product.name
        product_.category=product.category
        product_.price=product.price
        product_.minimum_stock=product.minimum_stock
        product_.sold_by_weight=product.sold_by_weight
        product_.stock=product.stock

        self._safe_commit()

        return product_      


    def get_product_by_name(self, name):
        return self.session.query(ProductModel).filter_by(name=name).first()

    def list_products(self):
        return self.session.query(ProductModel).all()

    # =========================
    # USERS
    # =========================

    def get_user_by_name(self, username):
        return self.session.query(UserModel).filter_by(username=username).first()

    def add_user(self, username, role, password):
        user = UserModel(username=username, role=role, password=password)
        self.session.add(user)
        self._safe_commit()

    # =========================
    # CUSTOMERS
    # =========================

    def add_customer(self, name, phone):
        customer = CustomerModel(name=name, phone=phone)
        self.session.add(customer)
        self._safe_commit()
        return customer


    def get_customer_by_name(self, name):
        return self.session.query(CustomerModel).filter_by(name=name).first()

    # =========================
    # SALES
    # =========================

    def add_sale(self, total, customer_id=None, delivery=None):
        sale = SaleModel(
            total=total,
            customer_id=customer_id,
            delivery_address=delivery,
        )
        self.session.add(sale)
        self._safe_commit()
        return sale

    def list_sales(self):
        return self.session.query(SaleModel).all()

    # =========================
    # CASH
    # =========================

    def open_cash(self, initial):
        cash = CashRegisterModel(initial_value=initial, closed=False)
        self.session.add(cash)
        self._safe_commit()
        return cash

    def get_open_cash(self):
        return self.session.query(CashRegisterModel).filter_by(closed=False).first()

    def close_cash(self):
        cash = self.get_open_cash()
        if cash:
            cash.closed = True
            self._safe_commit()
        return cash
    
    def get_cash(self):
        return self.session.query(CashRegisterModel).all()[0]
    
    # =========================
    # BATCH
    # =========================

    def add_batch(self, quantity, expiration_date):
        sale = BatchModel(
            quantity=quantity,
            expiration_date=expiration_date,
        )
        self.session.add(sale)
        self._safe_commit()
        return sale

    def list_batches(self):
        return self.session.query(BatchModel).all()



DB = Repository()