from __future__ import annotations

import click
from guara.transaction import Application
from guara import it
from datetime import datetime, date
from bakery.entities import User
from bakery.repository import DB
from bakery.exceptions import (
    BusinessError,
)
from bakery.helpers import (
    CURRENT_USER,
    low_stock_products,
    expiring_batches,
)
from bakery import transactions, preconditons

# ==========================================================
# CLICK CLI
# ==========================================================

app = Application()


@click.group()
def cli():
    """Sistema de Padaria usando Guará."""


@cli.command()
@click.option("--name", required=True)
@click.option("--category", default="Padaria")
@click.option("--price", type=float, required=True)
@click.option("--minimum-stock", type=float, default=0)
@click.option("--weight", is_flag=True)
@click.option("--expiration", required=True)
@click.option("--role", default="Gerente")
def create_product(name, category, price, minimum_stock, weight, expiration, role):
    user = User("usuario", role)
    if expiration:
        datetime.strptime(expiration, "%Y-%m-%d").date()
    try:
        (
            app.given(preconditons.HasManagerAccess, user=user)
            .and_(preconditons.HasNotRegistredProduct, name=name)
            .execute(
                transactions.CreateProduct,
                name=name,
                category=category,
                price=price,
                minimum_stock=minimum_stock,
                sold_by_weight=weight,
                expiration=expiration
            ).expects(it.IsTrue)
        )
        click.echo(f"Produto criado: {name}")
    except BusinessError as error:
        click.echo(str(error))


@cli.command()
@click.option("--name", required=True)
@click.option("--price", type=float, required=True)
@click.option("--role", default="Gerente")
def update_price(name, price, role):
    try:
        user = User("usuario", role)
        (
            app.given(preconditons.HasManagerAccess, user=user)
            .and_(preconditons.HasRegistredProduct, name=name)
            .execute(transactions.UpdateProductPrice, name=name, price=price)
        )
        click.echo(f"Novo preço de {name}: {price:.2f}")
    except BusinessError as error:
        click.echo(str(error))


@cli.command()
@click.option("--product", required=True)
@click.option("--quantity", type=float, required=True)
def add_stock(product, quantity):
    try:
        stock = (
            app.given(preconditons.HasRegistredProduct, name=product)
            .execute(transactions.AddStock, product_name=product, quantity=quantity)
            .result
        )
        click.echo(f"Novo estoque: {stock}")
    except BusinessError as error:
        click.echo(str(error))


@cli.command()
@click.option("--name", required=True)
@click.option("--phone", required=True)
def create_customer(name, phone):
    (
        app.given(preconditons.HasNotCustomer, name=name, phone=phone)
        .execute(transactions.RegisterCustomer, name=name, phone=phone)
    )
    click.echo(f"Cliente criado: {name}")


@cli.command()
@click.option("--product", required=True)
@click.option("--quantity", type=float, required=True)
@click.option("--customer")
@click.option("--discount", type=float, default=0)
@click.option("--money", type=float, default=0)
@click.option("--card", type=float, default=0)
@click.option("--delivery")
def sell(product, quantity, customer, discount, money, card, delivery):
    try:
        sale = (
            app.given(preconditons.HasStock, product_name=product, quantity=quantity)
            .and_(preconditons.IsProductInValidExpirationDate, product_name=product)
            .execute(transactions.RegisterSale,
            items=[(product, quantity)],
            customer_name=customer,
            discount=discount,
            payments={"Dinheiro": money, "Cartão": card},
            delivery=delivery).result
        )

        click.echo(f"Venda registrada. Total: R$ {sale.total:.2f}")

        if money > sale.total:
            click.echo(f"Troco: R$ {money - sale.total:.2f}")

        if delivery:
            click.echo(f"Entrega para: {delivery}")

    except BusinessError as error:
        click.echo(str(error))


@cli.command()
@click.option("--initial", type=float, required=True)
def open_cash(initial):
    try:
        (
            app.given(preconditons.HasNotOpenCash)
            .execute(transactions.OpenCashRegister, user=CURRENT_USER, initial_value=initial)
        )
        click.echo("Caixa aberto")
    except BusinessError as error:
        click.echo(str(error))


@cli.command()
@click.option("--amount", type=float, required=True)
def sangria(amount):
    (
        app
        .given(preconditons.HasOpenCash)
        .execute(transactions.WithdrawCash, amount=amount)
    )
    click.echo(f"Sangria registrada: R$ {amount:.2f}")


@cli.command()
@click.option("--role", default="Gerente")
def close_cash(role):
    try:
        user = User("usuario", role)
        result = (
            app
            .given(preconditons.HasManagerAccess, user=user)
            .given(preconditons.HasOpenCash)
            .execute(transactions.CloseCashRegister).result
        )

        click.echo(f"Fechamento realizado. Total vendido: R$ {result['total_sales']:.2f}")
    except BusinessError as error:
        click.echo(str(error))


@cli.command()
def low_stock():
    for product in low_stock_products():
        click.echo(f"{product.name}: Estoque Baixo ({product.stock})")


@cli.command()
def expiration_panel():
    for batch in expiring_batches():
        product = DB.products[batch.product_id]
        click.echo(f"{product.name} vence em {batch.expiration_date.isoformat()}")


@cli.command()
@click.option("--product", required=True)
@click.option("--quantity", type=float, required=True)
@click.option("--expiration", required=True)
def register_batch(product, quantity, expiration):
    (
        app
        .given(preconditons.HasProductInStock, name=product, quantity=quantity)
        .execute(
            transactions.RegisterBatch,
            product_name=product,
            quantity=quantity,
            expiration_date=datetime.strptime(expiration, "%Y-%m-%d").date())
    )
    click.echo(f"Lote registrado para {product} com validade {expiration}")


if __name__ == "__main__":
    cli()
