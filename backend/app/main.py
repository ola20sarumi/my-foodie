"""The web API."""

from typing import Annotated

from fastapi import Depends, FastAPI, Response

from app.models import Filters, Plan
from app.planner import build_plan
from app.recipes import DemoRecipes, RecipeSource

app = FastAPI(title="My Foodie", version="0.1.0")

_demo_recipes = DemoRecipes()


def get_recipe_source() -> RecipeSource:
    return _demo_recipes


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/plans")
def create_plan(
    filters: Filters,
    source: Annotated[RecipeSource, Depends(get_recipe_source)],
    response: Response,
) -> Plan:
    # Edamam doesn't allow results to be stored, so nothing should cache them.
    response.headers["Cache-Control"] = "no-store"
    return build_plan(source.find_candidates(filters), filters, source.name)
