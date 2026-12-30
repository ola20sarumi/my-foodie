"""Finding foods in ingredient text.

The word lists are a safety net behind the source's own labels. They can't
cover every food, so finding nothing is never proof that a recipe is safe.
Where a word is uncertain, the lists lean towards rejecting the recipe.
"""

import re
import unicodedata
from collections.abc import Iterable
from functools import lru_cache

from app.models import Allergen, Diet


def _words(text: str) -> tuple[str, ...]:
    return tuple(word.strip() for word in text.split(","))


ALLERGEN_WORDS: dict[Allergen, tuple[str, ...]] = {
    Allergen.PEANUT: _words("peanut, groundnut, satay, mixed nut, nut, monkey nut"),
    Allergen.TREE_NUT: _words(
        "almond, brazil nut, cashew, chestnut, hazelnut, macadamia, pecan, pine nut,"
        " pistachio, walnut, mixed nut, nut, marzipan, nougat, praline, frangipane,"
        " pesto, nutella"
    ),
    Allergen.DAIRY: _words(
        "milk, butter, buttermilk, cheese, cream, creme fraiche, custard, yogurt,"
        " yoghurt, ghee, whey, casein, kefir, paneer, feta, halloumi, mozzarella,"
        " parmesan, cheddar, ricotta, mascarpone, brie, pecorino, gruyere, pesto"
    ),
    Allergen.EGG: _words("egg, mayonnaise, mayo, aioli, meringue, hollandaise"),
    Allergen.GLUTEN: _words(
        "wheat, flour, bread, breadcrumb, pasta, spaghetti, linguine, penne,"
        " macaroni, lasagne, noodle, couscous, bulgur, barley, rye, spelt, semolina,"
        " seitan, oat, cracker, pastry, pitta, naan, tortilla, soy sauce, beer, udon,"
        " panko, malt"
    ),
    Allergen.SOY: _words("soy, soya, tofu, tempeh, miso, edamame, tamari, teriyaki"),
    Allergen.FISH: _words(
        "fish, anchovy, cod, haddock, halibut, mackerel, salmon, sardine, sea bass,"
        " trout, tuna, worcestershire sauce, caesar dressing"
    ),
    Allergen.SHELLFISH: _words(
        "shellfish, prawn, shrimp, crab, lobster, crayfish, scampi, mussel, clam,"
        " oyster, scallop, squid, calamari, octopus"
    ),
    Allergen.SESAME: _words("sesame, tahini, hummus, houmous, halva, dukkah, za atar"),
}

# Phrases that contain one of the words above without containing that food.
HARMLESS: dict[Allergen, tuple[str, ...]] = {
    Allergen.PEANUT: _words("brazil nut, pine nut, tiger nut"),
    Allergen.TREE_NUT: _words("chestnut mushroom, water chestnut, monkey nut"),
    Allergen.DAIRY: _words(
        "coconut milk, almond milk, oat milk, soy milk, soya milk, rice milk,"
        " coconut cream, coconut yogurt, peanut butter, almond butter, cashew butter,"
        " cocoa butter, butter bean, cream of tartar"
    ),
    Allergen.GLUTEN: _words(
        "gluten free flour, gluten free pasta, gluten free bread, gluten free oat,"
        " gluten free noodle, gluten free soy sauce, rice noodle, rice flour,"
        " corn flour, cornflour, almond flour, chickpea flour, corn tortilla"
    ),
    Allergen.SHELLFISH: _words("oyster mushroom"),
}

PORK = _words("pork, bacon, ham, gammon, chorizo, prosciutto, pancetta, salami, lard")
MEAT = (
    *PORK,
    *_words(
        "meat, beef, steak, veal, lamb, mutton, venison, chicken, turkey, duck, goose,"
        " poultry, sausage, pepperoni, mince, gelatine, gelatin, bone broth, liver,"
        " suet, oxtail"
    ),
)
HARMLESS_MEAT = _words(
    "vegetarian mince, vegan mince, soya mince, vegetarian sausage, vegan sausage"
)


@lru_cache(maxsize=4096)
def normalise(text: str) -> str:
    """Lower-case, without accents or punctuation: "Crème-Fraîche" matches."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    without_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w]+|_", " ", without_accents).split())


def _singular(word: str) -> str:
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith(("oes", "shes", "ches", "xes")):
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _options(phrase: str) -> set[str]:
    text = normalise(phrase)
    singular = _singular(text)
    options = {re.escape(text), re.escape(singular) + "(?:s|es)?"}
    if singular.endswith("y"):
        options.add(re.escape(singular[:-1]) + "(?:y|ies)")
    return options


@lru_cache(maxsize=512)
def _pattern(phrases: tuple[str, ...]) -> re.Pattern[str]:
    """Match whole words, singular or plural: "egg" finds "eggs", not "eggplant"."""
    options = set().union(*(_options(phrase) for phrase in phrases))
    # Longest first, so "coconut milk" is tried before a shorter match.
    ordered = sorted(options, key=lambda option: (-len(option), option))
    return re.compile(rf"\b(?:{'|'.join(ordered)})\b")


def find(
    phrases: Iterable[str], lines: Iterable[str], harmless: Iterable[str] = ()
) -> str | None:
    """Return the first line that mentions one of the phrases, or None."""
    wanted, ignored = tuple(phrases), tuple(harmless)
    if not wanted:
        return None
    for line in lines:
        text = normalise(line)
        if ignored:
            text = _pattern(ignored).sub(" , ", text)
        if _pattern(wanted).search(text):
            return line
    return None


def find_allergen(allergen: Allergen, lines: Iterable[str]) -> str | None:
    return find(ALLERGEN_WORDS[allergen], lines, HARMLESS.get(allergen, ()))


def find_forbidden_by_diet(diet: Diet, lines: list[str]) -> str | None:
    found = find(MEAT, lines, HARMLESS_MEAT)
    if found is None and diet is not Diet.PESCATARIAN:
        found = find_allergen(Allergen.FISH, lines) or find_allergen(
            Allergen.SHELLFISH, lines
        )
    if found is None and diet is Diet.VEGAN:
        found = (
            find_allergen(Allergen.DAIRY, lines)
            or find_allergen(Allergen.EGG, lines)
            or find(("honey",), lines)
        )
    return found


# "No nuts" has to rule out walnuts, even though the text doesn't say "nuts".
_GROUPS: dict[str, tuple[Allergen, ...]] = {
    "nut": (Allergen.PEANUT, Allergen.TREE_NUT),
    "tree nut": (Allergen.TREE_NUT,),
    "peanut": (Allergen.PEANUT,),
    "dairy": (Allergen.DAIRY,),
    "egg": (Allergen.EGG,),
    "gluten": (Allergen.GLUTEN,),
    "soy": (Allergen.SOY,),
    "soya": (Allergen.SOY,),
    "fish": (Allergen.FISH,),
    "shellfish": (Allergen.SHELLFISH,),
    "seafood": (Allergen.FISH, Allergen.SHELLFISH),
    "sesame": (Allergen.SESAME,),
}


def find_excluded(excluded: str, lines: list[str]) -> str | None:
    found = find((excluded,), lines)
    if found is not None:
        return found
    group = _singular(normalise(excluded))
    if group == "meat":
        return find(MEAT, lines, HARMLESS_MEAT)
    if group == "pork":
        return find(PORK, lines)
    for allergen in _GROUPS.get(group, ()):
        found = find_allergen(allergen, lines)
        if found is not None:
            return found
    return None
