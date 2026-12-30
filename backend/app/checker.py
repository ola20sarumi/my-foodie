"""Decide whether a recipe fits the filters.

There is no LLM and no network here. The same recipe and filters always give
the same answer, and missing information never counts as a pass.
"""

from collections.abc import Iterable

from app.ingredients import (
    find_allergen,
    find_excluded,
    find_forbidden_by_diet,
)
from app.models import Check, Filters, Recipe, Status


def check_recipe(recipe: Recipe, filters: Filters) -> list[Check]:
    """Return one result for each filter the user set."""
    return list(_checks(recipe, filters))


def passes(checks: Iterable[Check]) -> bool:
    return all(check.status is Status.PASS for check in checks)


def _checks(recipe: Recipe, filters: Filters) -> Iterable[Check]:
    if filters.meals:
        yield _one_of("meals", recipe.meals, filters.meals)
    if filters.cuisines:
        known = [recipe.cuisine] if recipe.cuisine else []
        yield _one_of("cuisines", known, filters.cuisines)
    for diet in filters.diets:
        yield _labelled_and_clear(
            f"diet: {diet}",
            recipe,
            labelled=diet in recipe.diets,
            label=str(diet),
            found=find_forbidden_by_diet(diet, recipe.ingredients),
        )
    for allergen in filters.allergens:
        yield _labelled_and_clear(
            f"allergen: {allergen}",
            recipe,
            labelled=allergen in recipe.free_from,
            label=f"{allergen}-free",
            found=find_allergen(allergen, [recipe.title, *recipe.ingredients]),
        )
    for excluded in filters.excluded_ingredients:
        yield _without(recipe, excluded)
    if filters.max_calories_per_serving is not None:
        yield _at_most(
            "max_calories_per_serving",
            recipe.calories_per_serving,
            filters.max_calories_per_serving,
            "calories per serving",
        )
    if filters.min_protein_per_serving_g is not None:
        yield _at_least(
            "min_protein_per_serving_g",
            recipe.protein_per_serving_g,
            filters.min_protein_per_serving_g,
            "g of protein per serving",
        )
    if filters.max_minutes is not None:
        # Some sources send 0 when they don't know the time.
        yield _at_most(
            "max_minutes", recipe.minutes or None, filters.max_minutes, "minutes"
        )


def _one_of(name: str, actual: list, wanted: list) -> Check:
    if not actual:
        return Check(filter=name, status=Status.UNKNOWN, reason="Not stated")
    matches = [str(value) for value in actual if value in wanted]
    return Check(
        filter=name,
        status=Status.PASS if matches else Status.FAIL,
        reason=f"Listed as {', '.join(matches or map(str, actual))}",
    )


def _labelled_and_clear(
    name: str, recipe: Recipe, *, labelled: bool, label: str, found: str | None
) -> Check:
    """Need the source's label and clean ingredients. Either can reject."""
    if found is not None:
        status, reason = Status.FAIL, f'Contains "{found}"'
    elif not labelled:
        status, reason = Status.UNKNOWN, f"Not labelled {label}"
    elif not recipe.ingredients:
        status, reason = Status.UNKNOWN, "No ingredients listed"
    else:
        status = Status.PASS
        reason = f"Labelled {label}, and nothing found in the ingredients"
    return Check(filter=name, status=status, reason=reason)


def _without(recipe: Recipe, excluded: str) -> Check:
    name = f"excluded: {excluded}"
    found = find_excluded(excluded, [recipe.title, *recipe.ingredients])
    if found is not None:
        return Check(filter=name, status=Status.FAIL, reason=f'Contains "{found}"')
    if not recipe.ingredients:
        return Check(filter=name, status=Status.UNKNOWN, reason="No ingredients listed")
    return Check(filter=name, status=Status.PASS, reason="Not found in the ingredients")


def _at_most(name: str, actual: float | None, limit: float, unit: str) -> Check:
    if actual is None:
        return Check(filter=name, status=Status.UNKNOWN, reason="Not stated")
    return Check(
        filter=name,
        status=Status.PASS if actual <= limit else Status.FAIL,
        reason=f"{_number(actual)} {unit}, limit {_number(limit)}",
    )


def _at_least(name: str, actual: float | None, minimum: float, unit: str) -> Check:
    if actual is None:
        return Check(filter=name, status=Status.UNKNOWN, reason="Not stated")
    return Check(
        filter=name,
        status=Status.PASS if actual >= minimum else Status.FAIL,
        reason=f"{_number(actual)} {unit}, minimum {_number(minimum)}",
    )


def _number(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")
