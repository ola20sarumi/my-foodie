import httpx2
import pytest

from app.main import app, get_recipe_source
from app.recipes import DemoRecipes


@pytest.fixture(autouse=True)
def demo_recipes_and_no_network(monkeypatch):
    """Tests never call Edamam, whatever is in .env on this computer."""

    def refuse(*_args, **_kwargs):
        pytest.fail("A test tried to use the network")

    monkeypatch.setattr(httpx2.HTTPTransport, "handle_request", refuse)
    app.dependency_overrides[get_recipe_source] = DemoRecipes
    yield
    app.dependency_overrides.clear()
