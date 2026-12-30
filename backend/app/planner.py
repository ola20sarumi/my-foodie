"""Build a meal plan from candidate recipes, using fixed rules."""

from collections import Counter
from collections.abc import Iterable

from app.checker import check_recipe, passes
from app.ingredients import find, normalise
from app.models import Check, Filters, Meal, Plan, PlannedRecipe, Recipe, RemovedBy
from app.settings import SourceName

DEFAULT_RECIPE_COUNT = 4

ALLERGY_WARNING = (
    "Allergy checks use the recipe's labels and ingredient names, and can miss"
    " things. Always read the full recipe and the food packaging."
)


def build_plan(
    candidates: Iterable[Recipe], filters: Filters, source: SourceName
) -> Plan:
    unique = _without_repeats(candidates)
    accepted: list[tuple[Recipe, list[Check]]] = []
    removed: Counter[str] = Counter()
    for recipe in unique:
        checks = check_recipe(recipe, filters)
        if passes(checks):
            accepted.append((recipe, checks))
        else:
            removed.update(c.filter for c in checks if not passes([c]))

    requested = filters.recipe_count or DEFAULT_RECIPE_COUNT
    planned = _choose(accepted, filters, requested)
    removed_by = [
        RemovedBy(filter=name, recipes=count)
        for name, count in sorted(removed.items(), key=lambda i: (-i[1], i[0]))
    ]
    return Plan(
        source=source,
        requested=requested,
        recipes=planned,
        candidates_checked=len(unique),
        removed_by=removed_by,
        messages=_messages(len(planned), requested, removed_by, filters),
    )


def _without_repeats(candidates: Iterable[Recipe]) -> list[Recipe]:
    seen: set[str] = set()
    unique = []
    # Sorting first means the order a source replies in can't change the plan.
    for recipe in sorted(candidates, key=lambda r: r.id):
        title = normalise(recipe.title)
        if title not in seen:
            seen.add(title)
            unique.append(recipe)
    return unique


def _choose(
    accepted: list[tuple[Recipe, list[Check]]], filters: Filters, requested: int
) -> list[PlannedRecipe]:
    """Fill one place at a time, taking the requested meals in turn."""
    remaining = list(accepted)
    meals = list(dict.fromkeys(filters.meals))
    used_cuisines: Counter[str] = Counter()
    chosen: list[PlannedRecipe] = []
    while remaining and len(chosen) < requested:
        wanted = meals[len(chosen) % len(meals)] if meals else None

        def rank(item: tuple[Recipe, list[Check]], wanted: Meal | None = wanted):
            recipe = item[0]
            return (
                wanted is not None and wanted not in recipe.meals,
                used_cuisines[recipe.cuisine or "unknown"],
                -_match_score(recipe, filters.search_terms),
                recipe.id,
            )

        best = min(remaining, key=rank)
        remaining.remove(best)
        recipe, checks = best
        used_cuisines[recipe.cuisine or "unknown"] += 1
        meal = wanted
        if wanted is not None and wanted not in recipe.meals:
            meal = next(m for m in meals if m in recipe.meals)
        chosen.append(
            PlannedRecipe(
                meal=meal,
                recipe=recipe,
                calories_per_serving=recipe.calories_per_serving,
                protein_per_serving_g=recipe.protein_per_serving_g,
                checks=checks,
            )
        )
    return chosen


def _match_score(recipe: Recipe, terms: list[str]) -> int:
    """A word in the title counts for more than one in the ingredients."""
    in_title = sum(find((term,), [recipe.title]) is not None for term in terms)
    in_ingredients = sum(find((t,), recipe.ingredients) is not None for t in terms)
    return 2 * in_title + in_ingredients


def _messages(
    found: int, requested: int, removed_by: list[RemovedBy], filters: Filters
) -> list[str]:
    messages = []
    if found < requested:
        message = f"Only {found} of {requested} recipes fit."
        if found == 0:
            message = "No recipes fit."
        if removed_by:
            top = removed_by[0]
            name = top.filter.replace("_", " ")
            message += (
                f' The filter that ruled out the most was "{name}" ({top.recipes}).'
            )
        messages.append(message)
    if filters.allergens:
        messages.append(ALLERGY_WARNING)
    return messages
