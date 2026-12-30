from typing import Any

from app.checker import check_recipe
from app.models import Allergen, Check, Cuisine, Diet, Filters, Meal, Recipe


def make_recipe(**changes: Any) -> Recipe:
    """A recipe that passes most filters. Tests change only what they need."""
    values: dict[str, Any] = {
        "id": "test",
        "title": "Test Stew",
        "meals": [Meal.DINNER],
        "cuisine": Cuisine.FRENCH,
        "servings": 4,
        "total_calories": 2000,
        "total_protein_g": 80,
        "minutes": 30,
        "diets": list(Diet),
        "free_from": list(Allergen),
        "ingredients": ["2 carrots", "1 onion"],
    }
    return Recipe(**(values | changes))


def only_check(recipe: Recipe, **filters: Any) -> Check:
    (check,) = check_recipe(recipe, Filters(**filters))
    return check
