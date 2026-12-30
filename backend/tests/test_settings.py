import pytest
from pydantic import ValidationError

from app.edamam import EdamamRecipes
from app.main import make_recipe_source
from app.recipes import DemoRecipes
from app.settings import Settings


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in ("RECIPE_SOURCE", "EDAMAM_APP_ID", "EDAMAM_APP_KEY"):
        monkeypatch.delenv(name, raising=False)


def test_demo_recipes_are_the_default():
    assert isinstance(make_recipe_source(Settings(_env_file=None)), DemoRecipes)


def test_edamam_can_be_chosen(monkeypatch):
    monkeypatch.setenv("RECIPE_SOURCE", "edamam")
    monkeypatch.setenv("EDAMAM_APP_ID", "test-id")
    monkeypatch.setenv("EDAMAM_APP_KEY", "test-key")

    source = make_recipe_source(Settings(_env_file=None))

    assert isinstance(source, EdamamRecipes)


def test_edamam_without_keys_is_refused(monkeypatch):
    monkeypatch.setenv("RECIPE_SOURCE", "edamam")

    with pytest.raises(ValueError, match="EDAMAM_APP_KEY is empty"):
        make_recipe_source(Settings(_env_file=None))


def test_mistakes_in_settings_do_not_print_the_keys(monkeypatch):
    monkeypatch.setenv("EDAMAM_APP_KEY", "very-secret")
    monkeypatch.setenv("RECIPE_SOURCE", "very-secret")

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)
    assert "very-secret" not in str(error.value)

    monkeypatch.delenv("RECIPE_SOURCE")
    assert "very-secret" not in repr(Settings(_env_file=None))
