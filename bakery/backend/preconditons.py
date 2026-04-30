from guara.abstract_transaction import AbstractTransaction
from datetime import date

from bakery.backend.repository import DB
from bakery.backend.exceptions import (
    BusinessError,
    CashAlreadyClosed,
    DatabaseErrorItemNotFound,
    DuplicateProduct,
    InsufficientStock,
    PermissionDenied,
    ProductExpired,
    CashAlreadyOpen,
    UserAlreadyCreated,
    UserAlreadyLogged,
)
from bakery.backend.transactions import UserSession

# ==========================================================
# PRE-CONDITIONS
# ==========================================================


class IsNotUserCreatedYet(AbstractTransaction):
    def do(self, username):
        try:
            DB.get_user_by_name(username)
        except DatabaseErrorItemNotFound:
            return
        raise UserAlreadyCreated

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


class AreValidValuesToCreateUser(AbstractTransaction):
    def do(self, name, secret, role):
        MAX_NAME_CHAR = 25
        MIN_SECRET_CHAR = 5
        assert name.strip() not in [None, ""], "Nome do usuário não pode ser vazio"
        assert len(name) <= MAX_NAME_CHAR, f"Nome do usuário não pode ter mais do que {MAX_NAME_CHAR} caracteres"
        assert secret not in [None, ""], "Senha do usuário não pode ser vazia"
        assert len(secret) >= MIN_SECRET_CHAR, f"Senha do usuário precisa ter {MIN_SECRET_CHAR} caracteres no mínimo"
        assert role.lower() in ["atendente", "gerente"], "Função do usuário precisa ser Atendente ou Gerente"
class IsRegistredProduct(AbstractTransaction):
    """
    name: str
    """

    def do(self, name):
        DB.get_product_by_name(name)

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


# =========================
# CASH REGISTER
# =========================


class IsOpenCashRegister(AbstractTransaction):
    def do(self):
        if DB.get_open_cash_register():
            return
        raise CashAlreadyClosed("Nenhum caixa aberto")


class IsNotOpenCashRegister(AbstractTransaction):
    def do(self):
        if DB.get_open_cash_register():
            raise CashAlreadyOpen("Já existe um caixa aberto")


# =========================
# USERS
# =========================
class IsUserLoggedIn(AbstractTransaction):
    def do(self):
        user = UserSession().current_user
        if not user:
            raise BusinessError("Usuário não autenticado")


class IsManager(AbstractTransaction):
    def do(self):
        current_user = UserSession().current_user
        user = DB.get_user_by_name(current_user.name)
        if user and user.role.lower() != "gerente":
            raise PermissionDenied("Acesso negado")
