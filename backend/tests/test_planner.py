import random

from app.models import Cuisine, Filters, Meal
from app.planner import ALLERGY_WARNING, build_plan
from app.settings import SourceName
from tests.helpers import make_recipe


def ids(plan):
    return [planned.recipe.id for planned in plan.recipes]


def test_the_order_recipes_arrive_in_does_not_change_the_plan():
    recipes = [
        make_recipe(id=str(n), title=f"Stew {chr(97 + n)}", cuisine=cuisine)
        for n, cuisine in enumerate(list(Cuisine)[:10])
    ]
    expected = ids(build_plan(recipes, Filters(recipe_count=5), SourceName.DEMO))

    for seed in range(20):
        random.Random(seed).shuffle(recipes)
        assert (
            ids(build_plan(recipes, Filters(recipe_count=5), SourceName.DEMO))
            == expected
        )


def test_the_same_title_is_only_used_once():
    recipes = [
        make_recipe(id="1", title="Tomato Basil Pasta"),
        make_recipe(id="2", title="Tomato-Basil PASTA"),
    ]
    plan = build_plan(recipes, Filters(recipe_count=2), SourceName.DEMO)

    assert ids(plan) == ["1"]


def test_prefers_a_different_cuisine_over_repeating_one():
    recipes = [
        make_recipe(id="1", title="A", cuisine=Cuisine.FRENCH),
        make_recipe(id="2", title="B", cuisine=Cuisine.FRENCH),
        make_recipe(id="3", title="C", cuisine=Cuisine.INDIAN),
    ]

    assert ids(build_plan(recipes, Filters(recipe_count=2), SourceName.DEMO)) == [
        "1",
        "3",
    ]


def test_prefers_the_better_match():
    recipes = [
        make_recipe(id="1", title="Stew", ingredients=["1 leek"]),
        make_recipe(id="2", title="Leek Soup", ingredients=["1 leek"]),
    ]
    filters = Filters(search_terms=["leek"], recipe_count=1)

    assert ids(build_plan(recipes, filters, SourceName.DEMO)) == ["2"]


def test_shares_places_between_the_requested_meals():
    recipes = [
        make_recipe(id="1", title="A", meals=[Meal.DINNER]),
        make_recipe(id="2", title="B", meals=[Meal.DINNER]),
        make_recipe(id="3", title="C", meals=[Meal.BREAKFAST]),
    ]
    filters = Filters(meals=["breakfast", "dinner"], recipe_count=3)
    plan = build_plan(recipes, filters, SourceName.DEMO)

    assert [(p.recipe.id, p.meal) for p in plan.recipes] == [
        ("3", "breakfast"),
        ("1", "dinner"),
        ("2", "dinner"),
    ]


def test_too_few_matches_returns_fewer_and_says_why():
    recipes = [
        make_recipe(id="1", title="A"),
        make_recipe(id="2", title="B", minutes=90),
        make_recipe(id="3", title="C", minutes=None),
    ]
    plan = build_plan(recipes, Filters(max_minutes=30, recipe_count=2), SourceName.DEMO)

    assert ids(plan) == ["1"]
    assert plan.messages == [
        "Only 1 of 2 recipes fit."
        ' The filter that ruled out the most was "max minutes" (2).'
    ]


def test_no_candidates_is_not_an_error():
    plan = build_plan([], Filters(), SourceName.DEMO)

    assert plan.recipes == []
    assert plan.messages == ["No recipes fit."]


def test_the_allergy_warning_is_always_shown_with_an_allergen():
    plan = build_plan([make_recipe()], Filters(allergens=["egg"]), SourceName.DEMO)

    assert ALLERGY_WARNING in plan.messages
