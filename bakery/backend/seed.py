# seed.py
from bakery.backend.repository import Repository

repo = Repository()

repo.add_user("foo", "Gerente", "foo")
repo.add_user("bla", "Atendente", "bla")
