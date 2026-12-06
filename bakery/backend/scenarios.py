from __future__ import annotations

from datetime import datetime

from guara import LOGGER, it
from guara.transaction import Application

from bakery.backend import preconditons, transactions
from bakery.backend.helpers import IsGreatherThanOrEqualTo
from bakery.backend.repository import DB


def scenario_login_user(username, secret):
    LOGGER.info("Login user")
    app = Application(DB)
    return (
        app.given(preconditons.IsNotUserLoggedIn, username=username)
        .when(transactions.AuthenticateUser, username=username, secret=secret)
        .then(it.IsNotNone)
        .result
    )


def scenario_open_cash(initial):
    LOGGER.info("Opening cash register")
    app = Application(DB)
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsNotOpenCashRegister)
        .when(
            transactions.OpenCashRegister,
            initial_value=initial,
        )
        .expects(it.IsNotNone)
        .so(preconditons.IsOpenCashRegister)
    )


def scenario_register_batch(product, quantity, expiration):
    app = Application(DB)
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsRegistredProduct, name=product)
        .execute(
            transactions.RegisterBatch,
            product_name=product,
            quantity=quantity,
            expiration_date=datetime.strptime(expiration, "%Y-%m-%d").date(),  # noqa
        )
    )


def scenario_close_cash(role):
    app = Application(DB)
    return (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsValidRole, role=role)
        .and_(preconditons.IsManager)
        .and_(preconditons.IsOpenCashRegister)
        .execute(transactions.CloseCashRegister)
        .result
    )


def scenario_sangria_withdraw_cash(amount):
    app = Application(DB)
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsOpenCashRegister)
        .when(transactions.WithdrawCash, amount=amount)
        .expects(it.IsEqualTo, amount)
    )


def scenario_list_products():
    app = Application(DB)
    return (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsOpenCashRegister)
        .when(transactions.ListProducts)
        .expects(it.IsNotNone)
        .result
    )


def scenario_list_users():
    app = Application(DB)
    result = (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager)
        .when(transactions.ListUsers)
        .expects(it.IsNotNone)
        .result
    )
    app.dump_history("dump.json")
    return result


def scenario_list_customers():
    app = Application(DB)
    return (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager)
        .when(transactions.ListCustomers)
        .expects(it.IsNotNone)
        .result
    )


def scenario_list_sales():
    app = Application(DB)
    return (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager)
        .when(transactions.ListSales)
        .expects(it.IsNotNone)
        .result
    )


def scenario_sell(product_id, quantity, customer_id, delivery):
    app = Application(DB)
    try:
        result = (
            app.given(preconditons.IsUserLoggedIn)
            .and_(preconditons.IsOpenCashRegister)
            .and_(preconditons.AreValidValuesToSell, quantity=quantity)
            .and_(preconditons.IsRegistredProduct, id_=product_id)
            .and_(
                preconditons.IsProductInValidExpirationDate,
                product_id=product_id,
            )
            .when(
                transactions.RegisterSale,
                # TODO convert items to product only
                items=[(product_id, quantity)],
                product_id=product_id,
                quantity=quantity,
                customer_id=customer_id,
                delivery=delivery,
            )
            .expects(it.IsNotNone)
            .result
        )
        if customer_id:
            app.execute(
                transactions.UpdateProductRating,
                items=[product_id],
                customer_id=customer_id,
            )
        return result
    except Exception as e:
        LOGGER.error(str(e))
        app.undo()
        raise


def scenario_reverse_sale(sale_id):
    app = Application(DB)
    return (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager)
        .when(transactions.ReverseSale, sale_id=sale_id)
        .expects(it.IsTrue)
        .result
    )


def scenario_pay_sale(sale_id, money, card, delivery):
    app = Application(DB)
    try:
        result = (
            app.given(preconditons.IsUserLoggedIn)
            .and_(preconditons.IsOpenCashRegister)
            .and_(preconditons.AreValidValuesToPay, money=money, card=card)
            .and_(
                preconditons.IsEnoughMoneyToBuy,
                money=money,
                card=card,
                sale_id=sale_id,
            )
            .when(transactions.Pay, money=money, card=card)
            .expects(it.IsNotNone)
            .result
        )
        return result
    except Exception as e:
        LOGGER.error(str(e))
        app.undo()
        raise


def scenario_recommend_products(customer_id, product_id):
    app = Application(DB)
    if customer_id:
        recommendations = (
            app.when(
                transactions.RecommendProduct,
                product_id=product_id,
                customer_id=customer_id,
            ).expects(it.IsNotNone)
        ).result
        if recommendations:
            for recommendation in recommendations:
                name = recommendation[0].name
                try:
                    app.given(
                        preconditons.HasProductInStock, product_name=name, quantity=1
                    )
                    return name
                except Exception:  # noqa
                    pass


def scenario_create_customer(name, phone):
    app = Application(DB)
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.HasNotCustomer, name=name, phone=phone)
        .execute(transactions.RegisterCustomer, name=name, phone=phone)
    )


def scenario_add_stock(product, quantity):
    app = Application(DB)
    LOGGER.info("Adding product to stock")
    return (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager)
        .and_(preconditons.IsRegistredProduct, name=product)
        .when(transactions.AddStock, product_name=product, quantity=quantity)
        .expects(IsGreatherThanOrEqualTo, quantity)
        .result
    )


def scenario_update_price(name, price):
    app = Application(DB)
    LOGGER.info("Updating price")
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager)
        .and_(preconditons.IsRegistredProduct, name=name)
        .when(transactions.UpdateProductPrice, name=name, price=price)
        .then(it.IsNotNone)
    )


def scenario_create_product(name, price, minimum_stock, weight):
    app = Application(DB)
    LOGGER.info("Creating product")
    (
        app.given(preconditons.IsUserLoggedIn)
        .and_(preconditons.IsManager)
        .and_(
            preconditons.AreValidValuesToRegistreProduct,
            price=price,
            minimum_stock=minimum_stock,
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


def scenario_create_user(name, secret, role):
    app = Application(DB)
    LOGGER.info("Creating user")
    (
        app.given(
            preconditons.AreValidValuesToCreateUser,
            name=name,
            secret=secret,
            role=role,
        )
        .and_(preconditons.IsNotUserCreatedYet, name=name)
        .when(
            transactions.CreateUser,
            name=name,
            secret=secret,
            role=role,
        )
        .expects(it.IsNotNone)
    )
