from __future__ import annotations

import click
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
from bakery.entities import Product, Customer, CashRegister, Batch, Sale, User, SaleItem
from bakery.repository import DB
from bakery.exceptions import (
    BusinessError,
    DuplicateProduct,
    InsufficientStock,
    PermissionDenied,
    ProductExpired,
    CashAlreadyOpen,
)
from bakery.helpers import (
    find_customer,
    find_product,
    CURRENT_USER,
    low_stock_products,
    expiring_batches,
)
from bakery.transactions import (
    WithdrawCash,
    CreateProduct,
    CashAlreadyOpen,
    CashRegister,
    UpdateProductPrice,
    AddStock,
    RegisterCustomer,
    RegisterBatch,
    RegisterSale,
    OpenCashRegister,
    CloseCashRegister,
)

# ==========================================================
# CLICK CLI
# ==========================================================


@click.group()
def cli():
    """Sistema de Padaria usando Guará."""


@cli.command()
@click.option("--name", required=True)
@click.option("--category", default="Padaria")
@click.option("--price", type=float, required=True)
@click.option("--minimum-stock", type=float, default=0)
@click.option("--weight", is_flag=True)
def create_product(name, category, price, minimum_stock, weight):
    try:
        product = CreateProduct(
            name=name,
            category=category,
            price=price,
            minimum_stock=minimum_stock,
            sold_by_weight=weight,
        ).execute()
        click.echo(f"Produto criado: {product.name}")
    except BusinessError as error:
        click.echo(str(error))


@cli.command()
@click.option("--product", required=True)
@click.option("--price", type=float, required=True)
@click.option("--role", default="Gerente")
def update_price(product, price, role):
    try:
        user = User("usuario", role)
        result = UpdateProductPrice(product, price, user).execute()
        click.echo(f"Novo preço de {result.name}: {result.price:.2f}")
    except BusinessError as error:
        click.echo(str(error))


@cli.command()
@click.option("--product", required=True)
@click.option("--quantity", type=float, required=True)
def add_stock(product, quantity):
    try:
        stock = AddStock(product, quantity).execute()
        click.echo(f"Novo estoque: {stock}")
    except BusinessError as error:
        click.echo(str(error))


@cli.command()
@click.option("--name", required=True)
@click.option("--phone", required=True)
def create_customer(name, phone):
    customer = RegisterCustomer(name, phone).execute()
    click.echo(f"Cliente criado: {customer.name}")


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
        sale = RegisterSale(
            items=[(product, quantity)],
            customer_name=customer,
            discount=discount,
            payments={"Dinheiro": money, "Cartão": card},
            delivery=delivery,
        ).execute()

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
        OpenCashRegister(CURRENT_USER, initial).execute()
        click.echo("Caixa aberto")
    except BusinessError as error:
        click.echo(str(error))


@cli.command()
@click.option("--amount", type=float, required=True)
def sangria(amount):
    WithdrawCash(amount).execute()
    click.echo(f"Sangria registrada: R$ {amount:.2f}")


@cli.command()
@click.option("--role", default="Gerente")
def close_cash(role):
    try:
        user = User("usuario", role)
        result = CloseCashRegister(user).execute()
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
    batch = RegisterBatch(
        product,
        quantity,
        datetime.strptime(expiration, "%Y-%m-%d").date(),
    ).execute()
    click.echo(f"Lote registrado para {product} com validade {batch.expiration_date}")


if __name__ == "__main__":
    cli()
