"""Every filter is tested for pass, fail, unknown and, for numbers, the limit."""

import pytest

from app.checker import check_recipe, passes
from app.models import Filters, Status
from tests.helpers import make_recipe, only_check

PASS, FAIL, UNKNOWN = Status.PASS, Status.FAIL, Status.UNKNOWN


@pytest.mark.parametrize(
    ("filters", "changes", "expected"),
    [
        # Totals are for 4 servings, so 2400 is exactly 600 each.
        ({"max_calories_per_serving": 600}, {"total_calories": 2396}, PASS),
        ({"max_calories_per_serving": 600}, {"total_calories": 2400}, PASS),
        ({"max_calories_per_serving": 600}, {"total_calories": 2401}, FAIL),
        ({"max_calories_per_serving": 600}, {"total_calories": None}, UNKNOWN),
        ({"max_calories_per_serving": 600}, {"servings": None}, UNKNOWN),
        ({"max_calories_per_serving": 600}, {"servings": 0}, UNKNOWN),
        ({"max_calories_per_serving": 600}, {"servings": -2}, UNKNOWN),
        ({"min_protein_per_serving_g": 20}, {"total_protein_g": 84}, PASS),
        ({"min_protein_per_serving_g": 20}, {"total_protein_g": 80}, PASS),
        ({"min_protein_per_serving_g": 20}, {"total_protein_g": 79}, FAIL),
        ({"min_protein_per_serving_g": 20}, {"total_protein_g": None}, UNKNOWN),
        ({"max_minutes": 30}, {"minutes": 29}, PASS),
        ({"max_minutes": 30}, {"minutes": 30}, PASS),
        ({"max_minutes": 30}, {"minutes": 31}, FAIL),
        ({"max_minutes": 30}, {"minutes": None}, UNKNOWN),
        ({"max_minutes": 30}, {"minutes": 0}, UNKNOWN),
        ({"meals": ["dinner"]}, {}, PASS),
        ({"meals": ["breakfast", "dinner"]}, {}, PASS),
        ({"meals": ["breakfast"]}, {}, FAIL),
        ({"meals": ["dinner"]}, {"meals": []}, UNKNOWN),
        ({"cuisines": ["french"]}, {}, PASS),
        ({"cuisines": ["indian"]}, {}, FAIL),
        ({"cuisines": ["french"]}, {"cuisine": None}, UNKNOWN),
        ({"diets": ["vegetarian"]}, {}, PASS),
        ({"diets": ["vegetarian"]}, {"ingredients": ["beef stock"]}, FAIL),
        ({"diets": ["vegetarian"]}, {"diets": []}, UNKNOWN),
        ({"diets": ["vegetarian"]}, {"ingredients": []}, UNKNOWN),
        ({"allergens": ["peanut"]}, {}, PASS),
        ({"allergens": ["peanut"]}, {"ingredients": ["satay sauce"]}, FAIL),
        ({"allergens": ["peanut"]}, {"title": "Peanut Stew"}, FAIL),
        ({"allergens": ["peanut"]}, {"free_from": []}, UNKNOWN),
        ({"allergens": ["peanut"]}, {"ingredients": []}, UNKNOWN),
        ({"excluded_ingredients": ["mushrooms"]}, {}, PASS),
        ({"excluded_ingredients": ["carrot"]}, {}, FAIL),
        ({"excluded_ingredients": ["carrot"]}, {"ingredients": []}, UNKNOWN),
    ],
)
def test_each_filter(filters, changes, expected):
    check = only_check(make_recipe(**changes), **filters)

    assert check.status is expected, check.reason
    assert check.reason


def test_unknown_does_not_pass():
    checks = check_recipe(make_recipe(minutes=None), Filters(max_minutes=30))

    assert not passes(checks)


def test_filters_that_are_not_set_are_not_checked():
    assert check_recipe(make_recipe(), Filters()) == []


def test_every_allergen_is_checked_separately():
    recipe = make_recipe(ingredients=["2 eggs"])
    checks = check_recipe(recipe, Filters(allergens=["peanut", "egg"]))

    assert [c.status for c in checks] == [PASS, FAIL]


def test_the_reason_does_not_round_away_the_problem():
    check = only_check(make_recipe(total_calories=2402), max_calories_per_serving=600)

    assert check.reason == "600.5 calories per serving, limit 600"
