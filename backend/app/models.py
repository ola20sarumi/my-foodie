"""The data that moves between the parts of the app."""

from enum import StrEnum
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)

from app.settings import SourceName


class Meal(StrEnum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    SNACK = "snack"


class Diet(StrEnum):
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    PESCATARIAN = "pescatarian"


class Allergen(StrEnum):
    PEANUT = "peanut"
    TREE_NUT = "tree nut"
    DAIRY = "dairy"
    EGG = "egg"
    GLUTEN = "gluten"
    SOY = "soy"
    FISH = "fish"
    SHELLFISH = "shellfish"
    SESAME = "sesame"


class Cuisine(StrEnum):
    AMERICAN = "american"
    BRITISH = "british"
    CHINESE = "chinese"
    FRENCH = "french"
    GREEK = "greek"
    INDIAN = "indian"
    ITALIAN = "italian"
    JAPANESE = "japanese"
    KOREAN = "korean"
    MEDITERRANEAN = "mediterranean"
    MEXICAN = "mexican"
    MIDDLE_EASTERN = "middle eastern"
    NORDIC = "nordic"
    SOUTH_EAST_ASIAN = "south east asian"


def _has_letters(text: str) -> str:
    # "!!!" can't be looked for in a recipe, so refuse it instead of ignoring it.
    if not any(character.isalpha() for character in text):
        raise ValueError("must contain at least one letter")
    return text


Phrase = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50),
    AfterValidator(_has_letters),
]


class Filters(BaseModel):
    """What the user asked for. Empty or null means "no preference"."""

    # Refusing unknown fields means a misspelled filter is an error, not a
    # filter that is silently ignored.
    model_config = ConfigDict(extra="forbid", frozen=True)

    search_terms: list[Phrase] = Field(default=[], max_length=5)
    meals: list[Meal] = []
    recipe_count: int | None = Field(default=None, ge=1, le=14)
    diets: list[Diet] = []
    allergens: list[Allergen] = []
    excluded_ingredients: list[Phrase] = Field(default=[], max_length=10)
    max_calories_per_serving: float | None = Field(
        default=None, gt=0, le=5000, allow_inf_nan=False
    )
    min_protein_per_serving_g: float | None = Field(
        default=None, ge=0, le=300, allow_inf_nan=False
    )
    max_minutes: int | None = Field(default=None, ge=1, le=1440)
    cuisines: list[Cuisine] = []


class Recipe(BaseModel):
    """A recipe from any source. Null means the source didn't say."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    title: str
    meals: list[Meal]
    cuisine: Cuisine | None
    servings: float | None
    # Totals for the whole recipe, which is how Edamam reports them.
    total_calories: float | None
    total_protein_g: float | None
    minutes: float | None
    # What the source claims. The checker doesn't take these on trust.
    diets: list[Diet]
    free_from: list[Allergen]
    ingredients: list[str]
    # For showing the recipe and crediting where it came from.
    image: str | None = None
    publisher: str | None = None
    url: str | None = None

    @property
    def calories_per_serving(self) -> float | None:
        return self._per_serving(self.total_calories)

    @property
    def protein_per_serving_g(self) -> float | None:
        return self._per_serving(self.total_protein_g)

    def _per_serving(self, total: float | None) -> float | None:
        if total is None or not self.servings or self.servings < 0:
            return None
        return total / self.servings


class Status(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"


class Check(BaseModel):
    """The result of comparing one recipe with one filter."""

    filter: str
    status: Status
    reason: str


class PlannedRecipe(BaseModel):
    meal: Meal | None
    recipe: Recipe
    calories_per_serving: float | None
    protein_per_serving_g: float | None
    checks: list[Check]


class RemovedBy(BaseModel):
    filter: str
    recipes: int


class Plan(BaseModel):
    source: SourceName
    requested: int
    recipes: list[PlannedRecipe]
    candidates_checked: int
    # How many recipes each filter turned away, largest first. One recipe can
    # be turned away by several filters.
    removed_by: list[RemovedBy]
    messages: list[str]
