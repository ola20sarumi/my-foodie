"""Edamam's side is faked with invented replies, so no real call is made."""

import logging
from base64 import b64encode

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.edamam import BUSY, NOT_SET_UP, UNAVAILABLE, EdamamRecipes, build_searches
from app.main import app, get_recipe_source
from app.models import Allergen, Cuisine, Diet, Filters, Meal
from app.rate_limit import RateLimiter
from app.recipes import RecipeSourceError
from tests.helpers import only_check

APP_ID, APP_KEY = "secret-id", "secret-key"
ENCODED = b64encode(f"{APP_ID}:{APP_KEY}".encode()).decode()


def edamam_recipe(**changes):
    values = {
        "uri": "recipe_1",
        "label": "Invented Lentil Pie",
        "image": "https://example.com/pie.jpg",
        "source": "Invented Kitchen",
        "url": "https://example.com/pie",
        "yield": 4.0,
        "calories": 2000.0,
        "totalTime": 30.0,
        "totalNutrients": {"PROCNT": {"label": "P", "quantity": 80.0, "unit": "g"}},
        "healthLabels": ["Vegetarian", "Pescatarian", "Peanut-Free", "Tree-Nut-Free"],
        "ingredientLines": ["200 g lentils", "1 onion"],
        "cuisineType": ["british"],
        "mealType": ["lunch/dinner"],
    }
    return values | changes


def reply(*recipes, **more):
    return httpx2.Response(200, json={"hits": [{"recipe": r} for r in recipes], **more})


def source(answer, limiter=None):
    """A source whose calls are answered by `answer`, and a list of the calls."""
    calls = []

    def handle(request):
        calls.append(request)
        result = answer(request) if callable(answer) else answer
        if isinstance(result, Exception):
            raise result
        return result

    transport = httpx2.MockTransport(handle)
    return EdamamRecipes(APP_ID, APP_KEY, transport, limiter), calls


def only_recipe(**changes):
    edamam, _ = source(reply(edamam_recipe(**changes)))
    (recipe,) = edamam.find_candidates(Filters())
    return recipe


def test_reads_a_recipe():
    recipe = only_recipe()

    assert recipe.title == "Invented Lentil Pie"
    assert recipe.meals == [Meal.LUNCH, Meal.DINNER]
    assert recipe.cuisine is Cuisine.BRITISH
    assert recipe.calories_per_serving == 500
    assert recipe.protein_per_serving_g == 20
    assert recipe.minutes == 30
    assert recipe.diets == [Diet.VEGETARIAN, Diet.PESCATARIAN]
    assert recipe.free_from == [Allergen.PEANUT, Allergen.TREE_NUT]
    assert recipe.publisher == "Invented Kitchen"
    assert recipe.url == "https://example.com/pie"


def test_a_time_of_zero_means_unknown():
    recipe = only_recipe(totalTime=0.0)

    assert recipe.minutes is None
    assert only_check(recipe, max_minutes=30).status == "unknown"


def test_shellfish_free_needs_all_three_labels():
    some = ["Shellfish-Free", "Crustacean-Free"]

    assert only_recipe(healthLabels=some).free_from == []
    assert only_recipe(healthLabels=[*some, "Mollusk-Free"]).free_from == ["shellfish"]


def test_unknown_names_and_missing_details_are_left_empty():
    edamam, _ = source(
        reply(
            {"uri": "1", "label": "Bare", "ingredientLines": []},
            edamam_recipe(cuisineType=["asian"], mealType=["teatime"]),
        )
    )
    bare, other = edamam.find_candidates(Filters())

    assert (bare.servings, bare.total_calories, bare.total_protein_g) == (None,) * 3
    assert (other.cuisine, other.meals) == (None, [])


def test_sends_every_filter():
    filters = Filters(
        search_terms=["mac & cheese", "leek"],
        meals=["dinner"],
        diets=["vegan"],
        allergens=["peanut", "shellfish"],
        excluded_ingredients=["mushroom"],
        max_calories_per_serving=600,
        min_protein_per_serving_g=20,
        max_minutes=30,
        cuisines=["middle eastern"],
    )
    (search,) = build_searches(filters)

    assert [pair for pair in search if pair[0] not in ("type", "field")] == [
        ("mealType", "Dinner"),
        ("q", "mac & cheese leek"),
        ("health", "vegan"),
        ("health", "peanut-free"),
        ("health", "shellfish-free"),
        ("health", "crustacean-free"),
        ("health", "mollusk-free"),
        ("cuisineType", "Middle Eastern"),
        ("excluded", "mushroom"),
        ("calories", "0-600"),
        ("nutrients[PROCNT]", "20+"),
        ("time", "1-30"),
    ]


def test_special_characters_arrive_unchanged():
    edamam, calls = source(reply())
    edamam.find_candidates(Filters(search_terms=["mac & cheese"]))

    assert calls[0].url.params["q"] == "mac & cheese"


def test_searches_separately_for_breakfast_main_meals_and_snacks():
    edamam, calls = source(reply(edamam_recipe()))
    edamam.find_candidates(Filters(meals=list(Meal)))

    assert [call.url.params.get_list("mealType") for call in calls] == [
        ["Breakfast"],
        ["Lunch", "Dinner"],
        ["Snack"],
    ]


def test_no_filters_still_sends_something_to_search_for():
    (search,) = build_searches(Filters())

    assert ("mealType", "Dinner") in search


@pytest.mark.parametrize(
    ("answer", "message", "retry_after"),
    [
        (httpx2.ReadTimeout("slow"), UNAVAILABLE, None),
        (httpx2.ConnectError("offline"), UNAVAILABLE, None),
        (httpx2.Response(500), UNAVAILABLE, None),
        (httpx2.Response(302), UNAVAILABLE, None),
        (httpx2.Response(401), NOT_SET_UP, None),
        (httpx2.Response(403), NOT_SET_UP, None),
        (httpx2.Response(429), BUSY, 60),
        (httpx2.Response(200, text="<html>"), UNAVAILABLE, None),
        (httpx2.Response(200, json=[]), UNAVAILABLE, None),
        (httpx2.Response(200, json={}), UNAVAILABLE, None),
        (httpx2.Response(200, json={"hits": None}), UNAVAILABLE, None),
        (httpx2.Response(200, json={"hits": [{}, None]}), UNAVAILABLE, None),
    ],
)
def test_failures_become_a_clear_message(answer, message, retry_after):
    edamam, _ = source(answer)

    with pytest.raises(RecipeSourceError) as error:
        edamam.find_candidates(Filters())
    assert str(error.value) == message
    assert error.value.retry_after == retry_after


def test_one_unreadable_recipe_does_not_lose_the_others():
    edamam, _ = source(reply(edamam_recipe(ingredientLines=None), edamam_recipe()))

    assert len(edamam.find_candidates(Filters())) == 1


def test_nothing_found_is_not_a_failure():
    edamam, _ = source(reply())

    assert edamam.find_candidates(Filters()) == []


def test_our_own_limit_stops_the_call_from_being_made():
    edamam, calls = source(reply(), RateLimiter(1))
    edamam.find_candidates(Filters())

    with pytest.raises(RecipeSourceError, match="Too many searches"):
        edamam.find_candidates(Filters())
    assert len(calls) == 1


def post_plan(edamam, body=None):
    app.dependency_overrides[get_recipe_source] = lambda: edamam
    return TestClient(app).post("/api/plans", json=body or {})


def test_api_checks_what_edamam_returns():
    """Edamam does return 19.9 g when asked for at least 20 g."""
    low = {"PROCNT": {"quantity": 79.6}}
    edamam, _ = source(
        reply(
            edamam_recipe(),
            edamam_recipe(uri="2", label="Nearly", totalNutrients=low),
        )
    )
    plan = post_plan(edamam, {"min_protein_per_serving_g": 20}).json()

    assert plan["source"] == "edamam"
    assert [p["recipe"]["title"] for p in plan["recipes"]] == ["Invented Lentil Pie"]


def test_api_says_when_to_try_again():
    edamam, _ = source(httpx2.Response(429))
    response = post_plan(edamam)

    assert response.status_code == 503
    assert response.headers["retry-after"] == "60"
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {"detail": BUSY}


@pytest.mark.parametrize(
    "answer",
    [
        reply(edamam_recipe(), _links={"next": {"href": f"https://e.com?k={APP_KEY}"}}),
        httpx2.Response(401, text=f"bad key {APP_KEY}"),
        httpx2.Response(200, text=f"not json {APP_KEY}"),
        httpx2.ConnectError(f"could not send {APP_ID} {APP_KEY} {ENCODED}"),
        reply(edamam_recipe(), {"label": APP_KEY}),
    ],
)
def test_keys_never_reach_the_address_the_reply_or_the_logs(answer, caplog):
    caplog.set_level(logging.DEBUG)
    edamam, calls = source(answer)
    response = post_plan(edamam)

    assert calls[0].headers["authorization"] == f"Basic {ENCODED}"
    assert "HTTP Request" in caplog.text or response.status_code == 502
    everything = f"{calls[0].url} {response.text} {response.headers} {caplog.text}"
    for secret in (APP_ID, APP_KEY, ENCODED):
        assert secret not in everything
