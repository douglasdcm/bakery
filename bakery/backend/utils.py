from bakery.backend.repository import DB, Repository


def get_total_sales():
    return sum(sale.total for sale in DB.get_repository().list_sales())