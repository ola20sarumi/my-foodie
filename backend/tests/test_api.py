import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_the_example_request_from_the_plan():
    """Four quick vegetarian dinners under 600 calories, no mushrooms or peanuts."""
    response = client.post(
        "/api/plans",
        json={
            "meals": ["dinner"],
            "recipe_count": 4,
            "diets": ["vegetarian"],
            "allergens": ["peanut"],
            "excluded_ingredients": ["mushrooms"],
            "max_calories_per_serving": 600,
            "max_minutes": 30,
        },
    )
    plan = response.json()

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert plan["source"] == "demo"
    assert len(plan["recipes"]) == 4
    for planned in plan["recipes"]:
        assert planned["meal"] == "dinner"
        assert planned["calories_per_serving"] <= 600
        assert len(planned["checks"]) == 6
        assert {check["status"] for check in planned["checks"]} == {"pass"}


def test_search_terms_choose_the_candidates():
    plan = client.post("/api/plans", json={"search_terms": ["lentils"]}).json()

    titles = {planned["recipe"]["title"] for planned in plan["recipes"]}
    assert titles == {"Red Lentil Dal", "Batch Lentil Soup"}


def test_an_impossible_request_explains_itself():
    plan = client.post("/api/plans", json={"max_calories_per_serving": 1}).json()

    assert plan["recipes"] == []
    assert plan["messages"][0].startswith("No recipes fit.")


@pytest.mark.parametrize("body", [{"recipe_count": 99}, {"max_calorie": 600}, []])
def test_bad_requests_are_refused(body):
    assert client.post("/api/plans", json=body).status_code == 422


def test_the_server_checks_its_settings_when_it_starts(monkeypatch):
    def broken():
        raise ValueError("EDAMAM_APP_KEY is empty")

    monkeypatch.setattr("app.main.get_recipe_source", broken)

    with pytest.raises(ValueError, match="is empty"), TestClient(app):
        pass
