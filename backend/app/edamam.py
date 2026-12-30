"""Real recipes from the Edamam Recipe Search API.

Edamam's rules don't allow results to be stored, so nothing here is saved or
cached. Filters are sent to Edamam to get better candidates, but the checker
still checks every recipe that comes back.
"""

import logging
from typing import Any

import httpx2
from pydantic import BaseModel, Field, ValidationError

from app.models import Allergen, Cuisine, Diet, Filters, Meal, Recipe
from app.rate_limit import RateLimiter
from app.recipes import RecipeSourceError
from app.settings import SourceName

type Params = list[tuple[str, str | int | float | bool | None]]

logger = logging.getLogger(__name__)

URL = "https://api.edamam.com/api/recipes/v2"
TIMEOUT_SECONDS = 10
# The cheapest Edamam plan allows 10 a minute. Stay below it.
CALLS_PER_MINUTE = 8

# Ask only for what we use.
FIELDS = (
    "uri",
    "label",
    "image",
    "source",
    "url",
    "yield",
    "calories",
    "totalTime",
    "totalNutrients",
    "healthLabels",
    "ingredientLines",
    "cuisineType",
    "mealType",
)

# Each group is a separate call. In one call, dinners crowd out breakfasts.
MEAL_GROUPS = ((Meal.BREAKFAST,), (Meal.LUNCH, Meal.DINNER), (Meal.SNACK,))

MEALS_IN_REPLY = {
    "breakfast": [Meal.BREAKFAST],
    "brunch": [Meal.BREAKFAST, Meal.LUNCH],
    "lunch/dinner": [Meal.LUNCH, Meal.DINNER],
    "lunch": [Meal.LUNCH],
    "dinner": [Meal.DINNER],
    "snack": [Meal.SNACK],
}

# Every label listed is needed before a recipe counts as free from the allergen.
LABELS: dict[Allergen, tuple[str, ...]] = {
    Allergen.PEANUT: ("peanut-free",),
    Allergen.TREE_NUT: ("tree-nut-free",),
    Allergen.DAIRY: ("dairy-free",),
    Allergen.EGG: ("egg-free",),
    Allergen.GLUTEN: ("gluten-free",),
    Allergen.SOY: ("soy-free",),
    Allergen.FISH: ("fish-free",),
    Allergen.SHELLFISH: ("shellfish-free", "crustacean-free", "mollusk-free"),
    Allergen.SESAME: ("sesame-free",),
}

BUSY = "Too many searches in the last minute. Please wait a moment and try again."
UNAVAILABLE = "The recipe service isn't available right now. Please try again later."
NOT_SET_UP = "The recipe service isn't set up correctly."


class _Nutrient(BaseModel):
    quantity: float


class _EdamamRecipe(BaseModel):
    """The parts of Edamam's reply that we use. Anything else is ignored."""

    uri: str = Field(min_length=1)
    label: str = Field(min_length=1)
    ingredient_lines: list[str] = Field(alias="ingredientLines")
    health_labels: list[str] = Field(default=[], alias="healthLabels")
    cuisine_type: list[str] = Field(default=[], alias="cuisineType")
    meal_type: list[str] = Field(default=[], alias="mealType")
    servings: float | None = Field(default=None, alias="yield")
    calories: float | None = None
    total_time: float | None = Field(default=None, alias="totalTime")
    total_nutrients: dict[str, _Nutrient] = Field(default={}, alias="totalNutrients")
    image: str | None = None
    source: str | None = None
    url: str | None = None

    def to_recipe(self) -> Recipe:
        labels = {label.casefold() for label in self.health_labels}
        meals = {
            meal
            for name in self.meal_type
            for meal in MEALS_IN_REPLY.get(name.casefold(), [])
        }
        known_cuisines = set(Cuisine)
        cuisines = [c.casefold() for c in self.cuisine_type]
        protein = self.total_nutrients.get("PROCNT")
        return Recipe(
            id=self.uri,
            title=self.label,
            meals=[meal for meal in Meal if meal in meals],
            cuisine=next((Cuisine(c) for c in cuisines if c in known_cuisines), None),
            servings=self.servings,
            total_calories=self.calories,
            total_protein_g=protein.quantity if protein else None,
            # Edamam sends 0 when it doesn't know the time.
            minutes=self.total_time or None,
            diets=[diet for diet in Diet if diet in labels],
            free_from=[a for a in Allergen if labels.issuperset(LABELS[a])],
            ingredients=self.ingredient_lines,
            image=self.image,
            publisher=self.source,
            url=self.url,
        )


class EdamamRecipes:
    name = SourceName.EDAMAM

    def __init__(
        self,
        app_id: str,
        app_key: str,
        transport: httpx2.BaseTransport | None = None,
        limiter: RateLimiter | None = None,
    ) -> None:
        if not app_id or not app_key:
            raise ValueError(
                "RECIPE_SOURCE is edamam, but EDAMAM_APP_ID or EDAMAM_APP_KEY is empty"
            )
        # The key goes in a header, not in the address. Addresses end up in logs.
        self._client = httpx2.Client(
            auth=(app_id, app_key), timeout=TIMEOUT_SECONDS, transport=transport
        )
        self._limiter = limiter or RateLimiter(CALLS_PER_MINUTE)

    def find_candidates(self, filters: Filters) -> list[Recipe]:
        searches = build_searches(filters)
        wait = self._limiter.reserve(len(searches))
        if wait:
            raise RecipeSourceError(BUSY, retry_after=wait)
        return [recipe for search in searches for recipe in self._search(search)]

    def _search(self, params: Params) -> list[Recipe]:
        # "from None" keeps the original error, which can hold request details,
        # out of the logs.
        try:
            response = self._client.get(URL, params=params)
        except httpx2.HTTPError as error:
            logger.error("Could not reach Edamam: %s", type(error).__name__)
            raise RecipeSourceError(UNAVAILABLE) from None

        if response.status_code != httpx2.codes.OK:
            logger.error("Edamam returned %s", response.status_code)
            if response.status_code == httpx2.codes.TOO_MANY_REQUESTS:
                raise RecipeSourceError(BUSY, retry_after=60)
            if response.status_code in (401, 403):
                raise RecipeSourceError(NOT_SET_UP)
            raise RecipeSourceError(UNAVAILABLE)

        try:
            hits = response.json()["hits"]
            if not isinstance(hits, list):
                raise TypeError
        except (ValueError, KeyError, TypeError):
            logger.error("Edamam sent a reply we can't read")
            raise RecipeSourceError(UNAVAILABLE) from None
        return _read_hits(hits)


def build_searches(filters: Filters) -> list[Params]:
    """Turn the filters into one set of parameters for each call to make."""
    shared: Params = []
    if filters.search_terms:
        shared.append(("q", " ".join(filters.search_terms)))
    shared += [("health", str(diet)) for diet in filters.diets]
    shared += [("health", label) for a in filters.allergens for label in LABELS[a]]
    shared += [("cuisineType", cuisine.title()) for cuisine in filters.cuisines]
    shared += [("excluded", text) for text in filters.excluded_ingredients]
    # Edamam's calorie and protein ranges are for one serving.
    if filters.max_calories_per_serving is not None:
        shared.append(("calories", f"0-{filters.max_calories_per_serving:g}"))
    if filters.min_protein_per_serving_g:
        shared.append(("nutrients[PROCNT]", f"{filters.min_protein_per_serving_g:g}+"))
    if filters.max_minutes is not None:
        shared.append(("time", f"1-{filters.max_minutes}"))

    groups = [
        [("mealType", meal.title()) for meal in group if meal in filters.meals]
        for group in MEAL_GROUPS
    ]
    searches = [group + shared for group in groups if group]
    if not searches:
        # Edamam needs at least one search parameter.
        searches = [shared or [("mealType", "Dinner")]]
    fixed = [("type", "public"), *(("field", field) for field in FIELDS)]
    return [search + fixed for search in searches]


def _read_hits(hits: list[Any]) -> list[Recipe]:
    recipes = []
    for hit in hits:
        try:
            recipes.append(_EdamamRecipe.model_validate(hit["recipe"]).to_recipe())
        except (ValidationError, KeyError, TypeError):
            continue
    unreadable = len(hits) - len(recipes)
    if unreadable:
        logger.warning("Skipped %s of %s unreadable recipes", unreadable, len(hits))
    if hits and not recipes:
        raise RecipeSourceError(UNAVAILABLE)
    return recipes
