"""Where recipes come from. Phase 4 adds Edamam behind the same interface."""

from functools import cached_property
from pathlib import Path
from typing import Protocol

from pydantic import TypeAdapter

from app.ingredients import find
from app.models import Filters, Recipe

DEMO_FILE = Path(__file__).with_name("demo_recipes.json")


class RecipeSource(Protocol):
    name: str

    def find_candidates(self, filters: Filters) -> list[Recipe]:
        """Return recipes worth checking. They still have to be checked."""
        ...


class DemoRecipes:
    """Recipes invented for this project, so it runs with no keys or network."""

    name = "demo"

    @cached_property
    def all(self) -> list[Recipe]:
        text = DEMO_FILE.read_text(encoding="utf-8")
        return TypeAdapter(list[Recipe]).validate_json(text)

    def find_candidates(self, filters: Filters) -> list[Recipe]:
        if not filters.search_terms:
            return self.all
        return [
            recipe
            for recipe in self.all
            if find(filters.search_terms, [recipe.title, *recipe.ingredients])
        ]
