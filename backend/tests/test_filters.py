import pytest
from pydantic import ValidationError

from app.models import Filters


def test_no_filters_is_allowed():
    assert Filters().recipe_count is None


@pytest.mark.parametrize(
    "bad",
    [
        {"recipe_count": 0},
        {"recipe_count": 15},
        {"max_calories_per_serving": 0},
        {"max_calories_per_serving": float("nan")},
        {"min_protein_per_serving_g": -1},
        {"max_minutes": 0},
        {"allergens": ["pollen"]},
        {"diets": ["carnivore"]},
        {"excluded_ingredients": ["   "]},
        {"excluded_ingredients": ["!!!"]},
        {"excluded_ingredients": ["x" * 51]},
        {"search_terms": ["a"] * 6},
        {"max_calorie": 600},
    ],
)
def test_bad_filters_are_refused(bad):
    with pytest.raises(ValidationError):
        Filters(**bad)
