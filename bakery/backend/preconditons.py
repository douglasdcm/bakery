from datetime import datetime, timezone

from guara.abstract_transaction import AbstractTransaction

from bakery.backend.constants import SESSION_FILE
from bakery.backend.entities import User
from bakery.backend.exceptions import (
    BusinessError,
    CashAlreadyClosed,
    CashAlreadyOpen,
    CustomerAlreadyCreated,
    DatabaseErrorItemNotFound,
    DuplicateProduct,
    InsufficientMoney,
    InsufficientStock,
    InvalidRole,
    PermissionDenied,
    ProductExpired,
    UserAlreadyCreated,
    UserAlreadyLogged,
)
from bakery.backend.repository import DB

# from bakery.backend.transactions import UserSession

# ==========================================================
# PRE-CONDITIONS
# ==========================================================


# Other
class UserSession:
    current_user: User | None = None

    def __init__(self):
        with open(SESSION_FILE, "r") as f:
            username = f.read()
            user = DB.get_user_by_name(username)
            if user and user.logged_in:
                UserSession.current_user = user


# =========================
# USERS
# =========================
class IsUserLoggedIn(AbstractTransaction):
    def do(self):
        user = UserSession().current_user
        if not user:
            raise BusinessError("Usuário não autenticado [User not logged in]")


class IsNotUserCreatedYet(AbstractTransaction):
    def do(self, name):
        try:
            self._driver.get_user_by_name(name)
        except DatabaseErrorItemNotFound:
            return
        raise UserAlreadyCreated


class IsNotDiscountHigh(AbstractTransaction):
    def do(self, discount):
        if discount > 0.2:
            raise BusinessError("Desconto acima do permitido [Discount too high]")


class IsEnoughMoneyToBuy(AbstractTransaction):
    def do(self, money, card, sale_id, discount=0):
        sale = self._driver.get_sale_by_id(sale_id)
        total = 0
        for item in sale.items:
            product = self._driver.get_product_by_id(item.product_id)
            total += product.price * item.quantity
        to_pay_with_discount = total - (total * discount)
        if money + card < to_pay_with_discount:
            raise InsufficientMoney(
                "Quantia não é suficiente para pagar a compra de "
                f"R$ {to_pay_with_discount:.2f} [Insufficient money to buy]"
            )


class AreValidValuesToSell(AbstractTransaction):
    def do(self, quantity=0):
        if quantity <= 0:
            raise BusinessError(
                "Quantidade precisa ser acima de 0 [Quantity must be greater than 0]"
            )


class AreValidValuesToPay(AbstractTransaction):
    def do(self, money=0, card=0):
        if money <= 0 and card <= 0:
            raise BusinessError(
                "Quantia tem que ser acima de R$ 0.00 [Amount must be greater than 0]"
            )


class AreValidValuesToRegistreProduct(AbstractTransaction):
    def do(self, price=0, minimum_stock=0):
        if price <= 0:
            raise BusinessError("Preço tem que ser acima de R$ 0.00 [Invalid price]")
        if minimum_stock <= 0:
            raise BusinessError(
                "Estoque mínimo precisa ser acima de 0 [Minimum stock is 0]"
            )


class AreValidValuesToCreateUser(AbstractTransaction):
    def do(self, name, secret, role):
        MAX_NAME_CHAR = 25
        MIN_SECRET_CHAR = 5
        if name.strip() in [None, ""]:
            raise BusinessError(
                "Nome do usuário não pode ser vazio [Name can not be empty]"
            )
        if len(name) > MAX_NAME_CHAR:
            raise BusinessError(
                f"Nome do usuário não pode ter mais do que {MAX_NAME_CHAR} caracteres [Name exceeded maximum value]"
            )
        if secret in [None, ""]:
            raise BusinessError(
                "Senha do usuário não pode ser vazia [Password can not be empty]"
            )
        if len(secret) < MIN_SECRET_CHAR:
            raise BusinessError(
                f"Senha do usuário precisa ter {MIN_SECRET_CHAR} caracteres no mínimo"
            )
        if role.lower() not in ["atendente", "gerente"]:
            raise BusinessError(
                "Função do usuário precisa ser Atendente ou Gerente [Ned to be manager or assistent]"
            )


class IsRegistredProduct(AbstractTransaction):
    """
    name: str
    """

    def do(self, name=None, id_=None):
        if not name and not id_:
            raise BusinessError(
                "Informe o nome ou o identificador do produto [Missing product identifier]"
            )
        try:
            if name:
                return self._driver.get_product_by_name(name)
            return self._driver.get_product_by_id(id_)
        except DatabaseErrorItemNotFound as error:
            raise BusinessError(
                f"Produto não encontrado [Product not found]: {error}"
            ) from error


class HasNotRegistredProduct(AbstractTransaction):
    def do(self, name):
        for product in self._driver.list_products():
            if product.name.lower() == name.lower():
                raise DuplicateProduct(
                    "Produto já cadastrado [Product already registred]"
                )


class HasNotCustomer(AbstractTransaction):
    def do(self, name, phone):
        if self._driver.get_customer_by_name(name):
            raise CustomerAlreadyCreated(
                "Cliente já cadastrado [Customer already registred]"
            )


class HasProductInStock(AbstractTransaction):
    def do(self, product_name, quantity):
        product = self._driver.get_product_by_name(product_name)
        if product.stock < quantity:
            raise InsufficientStock(
                f"Estoque insuficiente: {product.stock} [Low stock]"
            )


class IsProductInValidExpirationDate(AbstractTransaction):
    def do(self, product_name=None, product_id=None):
        if product_name:
            product = self._driver.get_product_by_name(product_name)
        elif product_id:
            product = self._driver.get_product_by_id(product_id)
        else:
            raise BusinessError(
                "Informe o nome ou o identificador do produto [Missing product identifier]"
            )
        expired_batches = [
            batch
            for batch in self._driver.list_batches()
            if batch.product_id == product.id
            and batch.expiration_date < datetime.now(tz=timezone.utc).date()
        ]
        if expired_batches:
            raise ProductExpired("Produto vencido [Expired product]")


class IsValidRole(AbstractTransaction):
    def do(self, role):
        if role is None or role.lower() not in ["atendente", "gerente"]:
            raise InvalidRole(
                f"Função inválida: {role} [Invalid role]"
            )


class IsNotUserLoggedIn(AbstractTransaction):
    def do(self, username):
        user = self._driver.get_user_by_name(username)
        if user.logged_in is True:
            raise UserAlreadyLogged(
                "Usuário já está logado [User already logged in]"
            )


# =========================
# CASH REGISTER
# =========================


class IsOpenCashRegister(AbstractTransaction):
    def do(self):
        if self._driver.get_open_cash_register():
            return
        raise CashAlreadyClosed("Nenhum caixa aberto [Cash already closed]")


class IsNotOpenCashRegister(AbstractTransaction):
    def do(self):
        if self._driver.get_open_cash_register():
            raise CashAlreadyOpen("Já existe um caixa aberto [Cash already open]")


class IsManager(AbstractTransaction):
    def do(self):

        current_user = UserSession().current_user
        user = self._driver.get_user_by_name(current_user.name)
        if user and user.role.lower() != "gerente":
            raise PermissionDenied("Acesso negado. Chame o gerente [Access denied. Call the manager.]")
