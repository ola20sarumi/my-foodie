"""Where recipes come from. app/edamam.py has the other source."""

from functools import cached_property
from pathlib import Path
from typing import Protocol

from pydantic import TypeAdapter

from app.ingredients import find
from app.models import Filters, Recipe
from app.settings import SourceName

DEMO_FILE = Path(__file__).with_name("demo_recipes.json")


class RecipeSourceError(Exception):
    """The source can't give us recipes. The message is safe to show users."""

    def __init__(self, message: str, retry_after: int | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class RecipeSource(Protocol):
    name: SourceName

    def find_candidates(self, filters: Filters) -> list[Recipe]:
        """Return recipes worth checking. They still have to be checked."""
        ...


class DemoRecipes:
    """Recipes invented for this project, so it runs with no keys or network."""

    name = SourceName.DEMO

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
