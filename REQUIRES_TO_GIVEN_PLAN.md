# Plan: Convert `requires` to Explicit Preconditions in `scenario_*` Functions

## 1. Objective

Move every `requires: ClassVar = [...]` contract out of transaction and precondition
classes and into the corresponding `scenario_*` function, using an explicit Guará
`Application.given(...).and_(...)` chain.

Also:

- Convert the single `ensures` declaration (`OpenCashRegister`) to an explicit
  `.so(...)` call.
- Remove the now-unused `requires` / `ensures` declarations and imports.
- Wire the CLI `pay` command to `scenario_pay_sale`.
- Fix the two pre-existing precondition argument mismatches so the checks actually
  run.

This plan is written so another AI session can execute it mechanically.

---

## 2. Decisions Taken

| Decision | Choice |
| --- | --- |
| What to do with `requires` declarations | Remove them all |
| `HasNotCustomer.requires` | Flatten into `scenario_create_customer` |
| Pre-existing mismatched checks | Fix to their intended arguments (see section 6.4) |
| Scenario syntax | One fluent chain per transaction |
| `scenario_sell` / `scenario_pay_sale` error handling | Keep explicit preconditions inside the existing `try` so `app.undo()` still runs |
| Scope | Convert both `requires` and `ensures` |
| CLI `pay` | Wire it to `scenario_pay_sale`; require at least one payment method; no normalization |
| Verification | Existing test suite only; no new tests or static guard test |
| Deliverable | This plan file; implementation is left to another session |

---

## 3. Baseline

Current test state before the change:

```text
34 passed, 8 skipped
```

Command used:

```bash
venv/bin/python -m pytest -q
```

---

## 4. Inventory

There are **16 `requires` declarations** and **1 `ensures` declaration**:

| # | Class | Kind | Current contract | Scenario that must make it explicit |
| --- | --- | --- | --- | --- |
| 1 | `CreateUser` | `requires` | `AreValidValuesToCreateUser`, `IsNotUserCreatedYet` | `scenario_create_user` |
| 2 | `CreateProduct` | `requires` | `IsUserLoggedIn`, `IsManager`, `AreValidValuesToRegistreProduct`, `HasNotRegistredProduct` | `scenario_create_product` |
| 3 | `UpdateProductPrice` | `requires` | `IsUserLoggedIn`, `IsManager`, `IsRegistredProduct` | `scenario_update_price` |
| 4 | `AddStock` | `requires` | `IsUserLoggedIn`, `IsManager`, `IsRegistredProduct` | `scenario_add_stock` |
| 5 | `RegisterBatch` | `requires` | `IsUserLoggedIn`, `IsRegistredProduct` | `scenario_register_batch` |
| 6 | `RegisterSale` | `requires` | `IsUserLoggedIn`, `IsOpenCashRegister`, `AreValidValuesToSell`, `IsRegistredProduct`, `IsProductInValidExpirationDate` | `scenario_sell` |
| 7 | `Pay` | `requires` | `IsUserLoggedIn`, `IsOpenCashRegister`, `AreValidValuesToPay`, `IsEnoughMoneyToBuy` | `scenario_pay_sale` |
| 8 | `OpenCashRegister` | `requires` | `IsUserLoggedIn`, `IsNotOpenCashRegister` | `scenario_open_cash` |
| 9 | `OpenCashRegister` | `ensures` | `IsOpenCashRegister` | `scenario_open_cash` |
| 10 | `WithdrawCash` | `requires` | `IsUserLoggedIn`, `IsOpenCashRegister` | `scenario_sangria_withdraw_cash` |
| 11 | `CloseCashRegister` | `requires` | `IsUserLoggedIn`, `IsManager`, `IsOpenCashRegister` | `scenario_close_cash` |
| 12 | `AuthenticateUser` | `requires` | `IsNotUserLoggedIn` | `scenario_login_user` |
| 13 | `ListProducts` | `requires` | `IsUserLoggedIn`, `IsOpenCashRegister` | `scenario_list_products` |
| 14 | `ListUsers` | `requires` | `IsUserLoggedIn`, `IsManager` | `scenario_list_users` |
| 15 | `ListCustomers` | `requires` | `IsUserLoggedIn`, `IsManager` | `scenario_list_customers` |
| 16 | `ListSales` | `requires` | `IsUserLoggedIn`, `IsManager` | `scenario_list_sales` |
| 17 | `HasNotCustomer` | `requires` | `IsUserLoggedIn` | `scenario_create_customer` |

`scenario_recommend_products` already uses an explicit `app.given(...)` and needs
no conversion.

No direct transaction callers were found outside `bakery/backend/scenarios.py`.
CLI, UI, and Claude orchestration all call `scenario_*` functions.

---

## 5. Exact Changes

### 5.1 Replace `bakery/backend/scenarios.py`

Use the code below. It preserves the existing logging, assertions, return values,
and `app.dump_history("dump.json")` call.

Key points:

- Each transaction gets a single fluent `given(...).and_(...)...when/execute(...)`
  chain in the original `requires` order.
- `scenario_sell` and `scenario_pay_sale` keep the chain inside their existing
  `try` block.
- `IsRegistredProduct` in `scenario_sell` now receives `id_=product_id`.
- `IsEnoughMoneyToBuy` in `scenario_pay_sale` now receives `sale_id=sale_id`.
- `HasNotCustomer` is preceded by `IsUserLoggedIn`.
- `scenario_open_cash` ends with `.so(preconditons.IsOpenCashRegister)` after the
  `.expects(it.IsNotNone)` assertion.

```python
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
```

### 5.2 Remove declarations from `bakery/backend/transactions.py`

Delete every `requires: ClassVar = [...]` block and the one `ensures: ClassVar = [...]`
block. The affected classes are:

- `CreateUser`
- `CreateProduct`
- `UpdateProductPrice`
- `AddStock`
- `RegisterBatch`
- `RegisterSale`
- `Pay`
- `OpenCashRegister` (`requires` and `ensures`)
- `WithdrawCash`
- `CloseCashRegister`
- `AuthenticateUser`
- `ListProducts`
- `ListUsers`
- `ListCustomers`
- `ListSales`

Then remove imports that become unused:

```python
from typing import ClassVar
from bakery.backend import preconditons
from bakery.backend.preconditons import IsManager, IsUserLoggedIn
```

Keep these imports because they are still used:

```python
from guara.abstract_transaction import AbstractTransaction
from surprise import dump

from bakery.backend.constants import SESSION_FILE
from bakery.backend.entities import Product, Sale, SaleItem, User
from bakery.backend.exceptions import BusinessError
from bakery.backend.repository import Repository
from bakery.backend.utils import get_total_sales
```

`preconditons` must no longer be referenced anywhere in `transactions.py` after
the deletion.

### 5.3 Remove `HasNotCustomer.requires` from `bakery/backend/preconditons.py`

Remove:

```python
class HasNotCustomer(AbstractTransaction):
    requires: ClassVar = [IsUserLoggedIn]

    def do(self, name, phone):
```

Change it back to:

```python
class HasNotCustomer(AbstractTransaction):
    def do(self, name, phone):
```

Also remove the now-unused import:

```python
from typing import ClassVar
```

No other `requires` or `ensures` remain in `preconditons.py`.

### 5.4 Wire CLI `pay` in `cli.py`

Add `scenario_pay_sale` to the imports from `bakery.backend.scenarios`:

```python
from bakery.backend.scenarios import (
    scenario_add_stock,
    scenario_close_cash,
    scenario_create_customer,
    scenario_create_product,
    scenario_create_user,
    scenario_list_customers,
    scenario_list_products,
    scenario_list_sales,
    scenario_list_users,
    scenario_login_user,
    scenario_open_cash,
    scenario_pay_sale,
    scenario_recommend_products,
    scenario_register_batch,
    scenario_sangria_withdraw_cash,
    scenario_sell,
    scenario_update_price,
)
```

Replace the `pay` command with:

```python
@cli.command()
@click.option("--sale-id", type=int, required=True)
@click.option("--money", type=int, default=0)
@click.option("--card", type=int, default=0)
def pay(sale_id, money, card):
    if money <= 0 and card <= 0:
        raise click.UsageError(
            "Informe --money e/ou --card [Payment method is required]"
        )

    try:
        sale = DB.get_sale_by_id(sale_id)
        scenario_pay_sale(sale_id, money, card, delivery=None)
        if money > sale.total:
            click.echo(f"Troco: R$ {money - sale.total:.2f}")
        else:
            click.echo("Pagamento aprovado [Payment approved]")
    except BusinessError as error:
        click.echo(str(error))
```

Notes:

- Click cannot express “`--money` OR `--card` is required” declaratively. The
  runtime `money <= 0 and card <= 0` check is the intended enforcement.
- Missing options default to `0`; there is no `None`-to-0 normalization inside
  `scenario_pay_sale`.
- The sum must still be at least the sale total; `IsEnoughMoneyToBuy` enforces
  that explicitly in the scenario.
- `scenario_pay_sale` keeps its existing `delivery` parameter for signature
  compatibility, even though it is unused.

---

## 6. Behavioral Notes

1. **Order is preserved.** Explicit preconditions appear in the same order as the
   old `requires` lists.

2. **Precondition failures still trigger `app.undo()` in sell/pay.** The explicit
   chains sit inside the existing `try` blocks.

3. **History changes.** Previously, `requires` were executed through a separate
   `Application` in Guará, so they were not part of the scenario's history. After
   this change, `given` calls are part of the same `Application`, so
   `app.dump_history("dump.json")` in `scenario_list_users` will now include
   precondition entries. This is expected.

4. **Four checks are fixed, not merely moved.** Guará's automatic `requires`
   execution filters transaction kwargs against each precondition's `do()`
   signature. Several preconditions received no usable arguments and were
   therefore silent no-ops:
   - `AddStock` passed `product_name`, but `IsRegistredProduct.do()` accepts
     `name` / `id_`. The plan passes `name=product`.
   - `RegisterBatch` passed `product_name`, but `IsRegistredProduct.do()` accepts
     `name` / `id_`. The plan passes `name=product`.
   - `RegisterSale` passed `product_id`, but `IsRegistredProduct.do()` accepts
     `name` / `id_`. The plan passes `id_=product_id`.
   - `Pay` never received `sale_id`, which `IsEnoughMoneyToBuy.do()` requires.
     The plan passes `sale_id=sale_id` explicitly.

   These checks now run earlier in the scenario rather than inside the
   transaction's `do()`. In the first three cases the transaction would usually
   fail later anyway when it looks up the product; the explicit precondition
   gives the failure a clearer name and location. `Pay` is the meaningful
   functional fix.

5. **`HasNotCustomer` no longer has an implicit login check.** The check is now
   explicit in `scenario_create_customer`.

6. **`ensures` becomes explicit.** `OpenCashRegister` no longer declares
   `ensures`; `scenario_open_cash` calls `.so(preconditons.IsOpenCashRegister)`.

7. **No direct transaction callers require updating.** Only `scenario_*`
   functions call the backend transactions, and all are covered here.

8. **`scenario_recommend_products` is unchanged.** It had no `requires` to
   convert and already demonstrates the desired `given(...)` style.

---

## 7. Verification

Run these after the implementation:

### 7.1 Confirm no contract declarations remain

```bash
grep -rn "requires\|ensures" bakery/backend --include='*.py'
```

Expected: no output.

### 7.2 Run the existing test suite

```bash
venv/bin/python -m pytest -q
```

Expected: `34 passed, 8 skipped`.

### 7.3 Format and lint

```bash
venv/bin/ruff format bakery/backend/scenarios.py bakery/backend/transactions.py bakery/backend/preconditons.py cli.py
venv/bin/ruff check bakery/backend/scenarios.py bakery/backend/transactions.py bakery/backend/preconditons.py cli.py
```

Expected: formatting applied and no lint errors.

### 7.4 Optional manual CLI smoke checks

These require a database with an open cash register, a logged-in manager, and an
existing sale:

```bash
python cli.py pay --sale-id 1 --money 100
python cli.py pay --sale-id 1 --card 100
python cli.py pay --sale-id 1
```

Expected:

- The first two either approve the payment or report the business error from the
  preconditions.
- The third exits with a usage error because neither payment method was
  informed.

The existing test suite does not cover `scenario_pay_sale` or the `pay` command,
so these smoke checks are optional but recommended.

---

## 8. Acceptance Criteria

- [ ] `bakery/backend/scenarios.py` contains an explicit
      `given(...).and_(...)` chain for every converted transaction.
- [ ] `bakery/backend/transactions.py` contains no `requires` or `ensures`
      declarations.
- [ ] `bakery/backend/preconditons.py` contains no `requires` declaration and no
      `ClassVar` import.
- [ ] `grep -rn "requires\|ensures" bakery/backend --include='*.py'` returns
      nothing.
- [ ] `IsRegistredProduct` receives `name=product` in `scenario_add_stock` and
      `scenario_register_batch`, and `id_=product_id` in `scenario_sell`.
- [ ] `IsEnoughMoneyToBuy` receives `sale_id=sale_id` in `scenario_pay_sale`.
- [ ] `scenario_create_customer` explicitly checks `IsUserLoggedIn` before
      `HasNotCustomer`.
- [ ] `scenario_open_cash` explicitly calls `.so(preconditons.IsOpenCashRegister)`.
- [ ] CLI `pay` calls `scenario_pay_sale` and rejects calls with neither
      `--money` nor `--card`.
- [ ] `venv/bin/python -m pytest -q` still reports `34 passed, 8 skipped`.
- [ ] Ruff format and lint pass.

---

## 9. Suggested Commit Message

```text
Move requires and ensures contracts into scenario functions

- Replace every transaction/precondition `requires` declaration with an
  explicit Guará `given(...).and_(...)` chain in the matching scenario.
- Convert `OpenCashRegister.ensures` to an explicit `.so(...)` call.
- Fix `IsRegistredProduct` and `IsEnoughMoneyToBuy` argument mismatches.
- Wire the CLI `pay` command to `scenario_pay_sale`.
```
