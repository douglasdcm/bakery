"""Scenario-level tests.

These tests consume the production scenarios directly: the same functions the
CLI and the desktop UI call. They are not a second implementation of the
workflow.
"""

import pytest

from bakery.backend import preconditons, transactions
from bakery.backend.database import engine
from bakery.backend.entities import Product, User
from bakery.backend.exceptions import BusinessError, CashAlreadyClosed
from bakery.backend.models import Base
from bakery.backend.repository import DB
from bakery.backend.scenarios import (
    scenario_close_cash,
    scenario_login_user,
    scenario_open_cash,
    scenario_reverse_sale,
    scenario_sell,
)


@pytest.fixture(scope="function", autouse=True)
def db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def session_file(tmp_path, monkeypatch):
    """Keep the session file out of the repository and out of other tests."""
    path = tmp_path / "session"
    path.write_text("")
    monkeypatch.setattr(preconditons, "SESSION_FILE", str(path))
    monkeypatch.setattr(transactions, "SESSION_FILE", str(path))
    return path


@pytest.fixture
def manager():
    DB.add_user(User(id=1, name="manager", role="Gerente", secret="secret123"))
    return scenario_login_user("manager", "secret123")


@pytest.fixture
def product():
    DB.add_product(
        Product(id=1, name="Bolo", price=10.0, minimum_stock=1, stock=20)
    )
    return DB.get_product_by_name("Bolo")


def test_scenario_sell_records_the_sale_and_decrements_stock(manager, product):
    scenario_open_cash(200)
    stock_before = DB.get_product_by_id(product.id).stock

    sale = scenario_sell(
        product_id=product.id,
        quantity=3,
        customer_id=None,
        delivery=None,
    )

    assert sale.total == 30.0
    assert DB.get_product_by_id(product.id).stock == stock_before - 3
    assert len(DB.list_sales()) == 1


def test_scenario_sell_rejects_invalid_quantity(manager, product):
    scenario_open_cash(200)

    with pytest.raises(BusinessError):
        scenario_sell(
            product_id=product.id,
            quantity=0,
            customer_id=None,
            delivery=None,
        )


def test_scenario_sell_rejects_when_the_cash_register_is_closed(manager, product):
    with pytest.raises(CashAlreadyClosed):
        scenario_sell(
            product_id=product.id,
            quantity=1,
            customer_id=None,
            delivery=None,
        )


def test_scenario_reverse_sale_restores_stock_and_removes_the_sale(manager, product):
    scenario_open_cash(200)
    stock_before = DB.get_product_by_id(product.id).stock
    sale = scenario_sell(
        product_id=product.id,
        quantity=2,
        customer_id=None,
        delivery=None,
    )

    assert scenario_reverse_sale(sale.id) is True
    assert DB.get_product_by_id(product.id).stock == stock_before
    assert DB.list_sales() == []


def test_scenario_close_cash_rejects_an_unknown_role(manager, product):
    scenario_open_cash(200)

    with pytest.raises(BusinessError):
        scenario_close_cash("intruso")
