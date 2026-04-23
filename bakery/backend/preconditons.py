from guara.abstract_transaction import AbstractTransaction
from datetime import date
from bakery.backend.entities import User
from bakery.backend.repository import DB, Repository
from bakery.backend.exceptions import (
    BusinessError,
    CashAlreadyClosed,
    DuplicateProduct,
    InsufficientStock,
    PermissionDenied,
    ProductExpired,
    CashAlreadyOpen,
    ProductNotFound,
    UserAlreadyLogged,
)
from bakery.backend.helpers import find_product, find_user
from bakery.backend.transactions import LOGIN_SESSION

# ==========================================================
# PRE-CONDITIONS
# ==========================================================


class HasRegistredProduct(AbstractTransaction):
    """
    name: str
    """

    def do(self, name):
        for product in DB.get_repository().list_products():
            if product.name.lower() == name.lower():
                return
        raise ProductNotFound("Produto não encontrado")


class HasProductInStock(AbstractTransaction):
    """
    name: str
    """

    def do(self, name, quantity=1):
        for product in DB.get_repository().list_products():
            if product.name.lower() == name.lower():
                if product.stock >= quantity:
                    return
        raise InsufficientStock("Estoque insuficiente")


class HasNotRegistredProduct(AbstractTransaction):
    def do(self, name):
        for product in DB.get_repository().list_products():
            if product.name.lower() == name.lower():
                raise DuplicateProduct("Produto já cadastrado")


class HasNotCustomer(AbstractTransaction):
    def do(self, name, phone):
        for customer in DB.get_repository().customers.values():
            if customer.name.lower() == name.lower() and customer.phone == phone:
                raise DuplicateProduct("Cliente já cadastrado")


class HasNotOpenCash(AbstractTransaction):
    def do(self):
        if DB.get_repository().get_cash() and DB.get_repository().get_cash().closed_at is None:
            raise CashAlreadyOpen("Já existe um caixa aberto")


class HasOpenCash(AbstractTransaction):
    def do(self):
        if DB.get_repository().get_cash() and DB.get_repository().get_cash().closed_at is None:
            return
        raise CashAlreadyClosed("Nenhum caixa aberto")


class HasStock(AbstractTransaction):
    def do(self, product_name, quantity):
        product = find_product(product_name)
        if product.stock < quantity:
            raise InsufficientStock("Estoque insuficiente")


class IsProductInValidExpirationDate(AbstractTransaction):
    def do(self, product_name):
        product = find_product(product_name)
        expired_batches = [
            batch
            for batch in DB.get_repository().list_batches()
            if batch.product_id == product.id and batch.expiration_date < date.today()
        ]
        if expired_batches:
            raise ProductExpired("Produto vencido")


class IsValidRole(AbstractTransaction):
    def do(self, role):
        pass

class IsNotUserLoggedIn(AbstractTransaction):
    def do(self, username):
        user = find_user(username)
        if user.logged_in is True:
            raise UserAlreadyLogged("Usuário já está logado")

class IsOpenCashRegister(AbstractTransaction):
    def __init__(self, user: User, initial_value):
        self.user = user
        self.initial_value = initial_value

    def do(self):
        if DB.get_repository().get_cash() and DB.get_repository().get_cash().closed_at is None:
            raise CashAlreadyOpen("Já existe um caixa aberto")


class IsUserLogged(AbstractTransaction):
    def do(self):
        return
        user = LOGIN_SESSION.current_user

        if not user:
            raise BusinessError("Usuário não autenticado")

class HasManagerAccess(AbstractTransaction):
    def do(self, user):
        if user.role != "Gerente":
            raise PermissionDenied("Acesso negado")
