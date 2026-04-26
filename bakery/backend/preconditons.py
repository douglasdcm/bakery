from guara.abstract_transaction import AbstractTransaction
from datetime import date
from bakery.backend.entities import User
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
    UserAlreadyLogged,
)
from bakery.backend.transactions import LOGIN_SESSION

# ==========================================================
# PRE-CONDITIONS
# ==========================================================


class IsEnoughMoneyToBuy(AbstractTransaction):
    def do(self, money, card, product_name, quantity, discount):
        product = DB.get_product_by_name(product_name)
        to_pay = product.price * quantity
        to_pay_with_discount = to_pay - (to_pay * discount)
        assert (
            money + card >= to_pay_with_discount
        ), f"Quantia não é suficiente para pagar a compra de R$ {to_pay_with_discount}"


class AreValidValuesToSell(AbstractTransaction):
    def do(self, money=0, quantity=0):
        assert money > 0, "Quantia tem que ser acima de R$ 0.00"
        assert quantity > 0, "Quantidade precisa ser acima de 0"


class AreValidValuesToRegistreProduct(AbstractTransaction):
    def do(self, price=0, minimum_stock=0):
        assert price > 0, "Preço tem que ser acima de R$ 0.00"
        assert minimum_stock > 0, "Estoque mínimo precisa ser acima de 0"


class IsRegistredProduct(AbstractTransaction):
    """
    name: str
    """

    def do(self, name):
        for product in DB.list_products():
            if product.name.lower() == name.lower():
                return
        raise ProductNotFound("Produto não encontrado")


class HasProductInStock(AbstractTransaction):
    """
    name: str
    """

    def do(self, name, quantity=1):
        for product in DB.list_products():
            if product.name.lower() == name.lower():
                if product.stock >= quantity:
                    return
        raise InsufficientStock("Estoque insuficiente")


class HasNotRegistredProduct(AbstractTransaction):
    def do(self, name):
        for product in DB.list_products():
            if product.name.lower() == name.lower():
                raise DuplicateProduct("Produto já cadastrado")


class HasNotCustomer(AbstractTransaction):
    def do(self, name, phone):
        if DB.get_customer_by_name(name):
            raise DuplicateProduct("Cliente já cadastrado")


def _has_open_cash():
    return DB.get_cash_register() and DB.get_cash_register().closed_at is False


class HasNotOpenCash(AbstractTransaction):
    def do(self):
        if _has_open_cash():
            raise CashAlreadyOpen("Já existe um caixa aberto")


class HasOpenCash(AbstractTransaction):
    def do(self):
        if _has_open_cash():
            return
        raise CashAlreadyClosed("Nenhum caixa aberto")


class HasStock(AbstractTransaction):
    def do(self, product_name, quantity):
        product = DB.get_product_by_name(product_name)
        if product.stock < quantity:
            raise InsufficientStock("Estoque insuficiente")


class IsProductInValidExpirationDate(AbstractTransaction):
    def do(self, product_name):
        product = DB.get_product_by_name(product_name)
        expired_batches = [
            batch
            for batch in DB.list_batches()
            if batch.product_id == product.id and batch.expiration_date < date.today()
        ]
        if expired_batches:
            raise ProductExpired("Produto vencido")


class IsValidRole(AbstractTransaction):
    def do(self, role):
        pass


class IsNotUserLoggedIn(AbstractTransaction):
    def do(self, username):
        user = DB.get_user_by_name(username)
        if user.logged_in is True:
            raise UserAlreadyLogged("Usuário já está logado")


class IsOpenCashRegister(AbstractTransaction):
    def __init__(self, user: User, initial_value):
        self.user = user
        self.initial_value = initial_value

    def do(self):
        if DB.get_cash_register() and DB.get_cash_register().closed_at is None:
            raise CashAlreadyOpen("Já existe um caixa aberto")


class IsUserLoggedIn(AbstractTransaction):
    def do(self):
        return
        user = LOGIN_SESSION.current_user

        if not user:
            raise BusinessError("Usuário não autenticado")


class IsManager(AbstractTransaction):
    def do(self, user=None):
        if user and user.role != "Gerente":
            raise PermissionDenied("Acesso negado")
