"""The web API."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.edamam import EdamamRecipes
from app.models import Filters, Plan
from app.planner import build_plan
from app.recipes import DemoRecipes, RecipeSource, RecipeSourceError
from app.settings import Settings, SourceName

NO_STORE = {"Cache-Control": "no-store"}


def make_recipe_source(settings: Settings) -> RecipeSource:
    if settings.recipe_source is SourceName.DEMO:
        return DemoRecipes()
    return EdamamRecipes(
        settings.edamam_app_id.get_secret_value(),
        settings.edamam_app_key.get_secret_value(),
    )


@lru_cache
def get_recipe_source() -> RecipeSource:
    """One source for the whole app, so that everyone shares its call limit."""
    return make_recipe_source(Settings())


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Wrong settings stop the server from starting, not the first search.
    get_recipe_source()
    yield


class Problem(BaseModel):
    detail: str


app = FastAPI(title="My Foodie", version="0.1.0", lifespan=lifespan)


@app.exception_handler(RecipeSourceError)
def source_failed(_: Request, error: RecipeSourceError) -> JSONResponse:
    headers = dict(NO_STORE)
    status = 502
    if error.retry_after is not None:
        status = 503
        headers["Retry-After"] = str(error.retry_after)
    return JSONResponse({"detail": str(error)}, status, headers)


@app.get("/api/health")
def health() -> dict[str, str]:
    """Says the server is running. It never calls Edamam."""
    return {"status": "ok"}


@app.post(
    "/api/plans",
    responses={
        502: {"model": Problem, "description": "The recipe service failed"},
        503: {"model": Problem, "description": "Too many searches. Try again soon"},
    },
)
def create_plan(
    filters: Filters,
    source: Annotated[RecipeSource, Depends(get_recipe_source)],
    response: Response,
) -> Plan:
    # Edamam doesn't allow results to be stored, so nothing should cache them.
    response.headers.update(NO_STORE)
    return build_plan(source.find_candidates(filters), filters, source.name)
