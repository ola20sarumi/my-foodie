"""The demo recipes include traps. These tests prove that each one is caught."""

from itertools import product

import pytest

from app.checker import check_recipe, passes
from app.ingredients import find_allergen
from app.models import Allergen, Diet, Filters, Meal
from app.planner import build_plan
from app.recipes import DemoRecipes
from app.settings import SourceName

RECIPES = {recipe.id: recipe for recipe in DemoRecipes().all}


@pytest.mark.parametrize(
    ("recipe_id", "filters"),
    [
        ("demo-garden-skewers", {"allergens": ["peanut"]}),
        ("demo-creamy-leek-potatoes", {"diets": ["vegetarian"]}),
        ("demo-herby-potato-soup", {"max_minutes": 60}),
        ("demo-batch-lentil-soup", {"max_calories_per_serving": 5000}),
        ("demo-sweet-potato-bake", {"max_calories_per_serving": 600}),
    ],
)
def test_traps_are_rejected(recipe_id, filters):
    recipe = RECIPES[recipe_id]

    assert not passes(check_recipe(recipe, Filters(**filters)))


def test_exactly_on_the_limit_is_accepted():
    recipe = RECIPES["demo-rice-stuffed-peppers"]

    assert passes(check_recipe(recipe, Filters(max_calories_per_serving=600)))


def test_labels_and_ingredients_agree_except_for_the_trap():
    wrong = {
        (recipe.id, allergen)
        for recipe, allergen in product(RECIPES.values(), Allergen)
        if (find_allergen(allergen, recipe.ingredients) is None)
        != (allergen in recipe.free_from)
    }

    assert wrong == {("demo-garden-skewers", Allergen.PEANUT)}


def test_plans_keep_their_promises_for_many_filter_combinations():
    """Re-check plans here with simple rules that don't use the checker."""
    combinations = product(
        [None, *Meal], [None, *Diet], [None, *Allergen], [None, 300, 600], [None, 20]
    )
    for meal, diet, allergen, calories, minutes in combinations:
        filters = Filters(
            meals=[meal] if meal else [],
            diets=[diet] if diet else [],
            allergens=[allergen] if allergen else [],
            max_calories_per_serving=calories,
            max_minutes=minutes,
            recipe_count=5,
        )
        plan = build_plan(RECIPES.values(), filters, SourceName.DEMO)
        titles = [p.recipe.title for p in plan.recipes]
        assert len(titles) == len(set(titles)) <= 5
        for recipe in (p.recipe for p in plan.recipes):
            assert meal is None or meal in recipe.meals
            assert diet is None or diet in recipe.diets
            assert allergen is None or allergen in recipe.free_from
            if calories:
                assert recipe.total_calories <= calories * recipe.servings
            if minutes:
                assert 0 < recipe.minutes <= minutes
