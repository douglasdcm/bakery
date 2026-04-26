from __future__ import annotations

from guara.transaction import Application
from guara import it
from datetime import datetime
from bakery.backend import preconditons

from bakery.backend import transactions
from bakery.backend.entities import User
import logging

from bakery.backend.helpers import IsGreatherThanOrEqualTo

LOGGER = logging.getLogger(__name__)

app = Application()


def scenario_login_user(username, secret):
    return (
        app.given(preconditons.IsNotUserLoggedIn, username=username)
        .execute(transactions.AuthenticateUser, username=username, secret=secret)
        .result
    )


def scenario_open_cash(initial):
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsNotOpenCashRegister)
        .when(
            transactions.OpenCashRegister,
            user=transactions.LOGIN_SESSION.current_user,
            initial_value=initial,
        )
        .expects(it.IsNotNone)
    )


def scenario_register_batch(product, quantity, expiration):
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsRegistredProduct, name=product)
        .execute(
            transactions.RegisterBatch,
            product_name=product,
            quantity=quantity,
            expiration_date=datetime.strptime(expiration, "%Y-%m-%d").date(),
        )
    )


def scenario_close_cash(role):
    user = User("usuario", role)
    return (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager, user=user)
        .given(preconditons.IsOpenCashRegister)
        .execute(transactions.CloseCashRegister)
        .result
    )


def scenario_sangria_withdraw_cash(amount):
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsOpenCashRegister)
        .when(transactions.WithdrawCash, amount=amount)
        .expects(it.IsEqualTo, amount)
    )


def scenario_sell(product, quantity, customer, discount, money, card, delivery):
    return (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsOpenCashRegister)
        .and_(preconditons.AreValidValuesToSell, money=money, quantity=quantity)
        .and_(
            preconditons.IsEnoughMoneyToBuy,
            money=money,
            card=card,
            product_name=product,
            quantity=quantity,
            discount=discount,
        )
        .and_(preconditons.HasStock, product_name=product, quantity=quantity)
        .and_(preconditons.IsProductInValidExpirationDate, product_name=product)
        .when(
            transactions.RegisterSale,
            items=[(product, quantity)],
            customer_name=customer,
            discount=discount,
            payments={"Dinheiro": money, "Cartão": card},
            delivery=delivery,
        )
        .expects(it.IsNotNone)
        .result
    )


def scenario_create_customer(name, phone):
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.HasNotCustomer, name=name, phone=phone)
        .execute(transactions.RegisterCustomer, name=name, phone=phone)
    )


def scenario_add_stock(product, quantity):
    return (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager)
        .and_(preconditons.IsRegistredProduct, name=product)
        .when(transactions.AddStock, product_name=product, quantity=quantity)
        .expects(IsGreatherThanOrEqualTo, quantity)
        .result
    )


def scenario_update_price(name, price, user):
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager)
        .and_(preconditons.IsManager, user=user)
        .and_(preconditons.IsRegistredProduct, name=name)
        .execute(transactions.UpdateProductPrice, name=name, price=price)
    )


def scenario_create_product(name, price, minimum_stock, weight, role):
    user = User("usuario", role)
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager, user=user)
        .and_(
            preconditons.AreValidValuesToRegistreProduct, price=price, minimum_stock=minimum_stock
        )
        .and_(preconditons.HasNotRegistredProduct, name=name)
        .when(
            transactions.CreateProduct,
            name=name,
            price=price,
            minimum_stock=minimum_stock,
            sold_by_weight=weight,
        )
        .expects(it.IsTrue)
    )
