import pytest

from app.ingredients import find, find_allergen, find_excluded, find_forbidden_by_diet
from app.models import Allergen, Diet


@pytest.mark.parametrize(
    ("word", "line"),
    [
        ("mushrooms", "1 large mushroom"),
        ("mushroom", "200 g chestnut mushrooms"),
        ("tomato", "3 tomatoes"),
        ("tomatoes", "1 tomato"),
        ("berries", "1 berry"),
        ("anchovy", "4 anchovies"),
        ("jalapeno", "2 jalapeños"),
        ("creme fraiche", "2 tbsp Crème-Fraîche"),
        ("hummus", "100 g hummus"),
    ],
)
def test_finds_singular_plural_and_accented_words(word, line):
    assert find([word], [line]) == line


@pytest.mark.parametrize(
    ("word", "line"),
    [("egg", "2 eggplants"), ("ham", "1 hamper"), ("nut", "1 butternut squash")],
)
def test_ignores_words_inside_other_words(word, line):
    assert find([word], [line]) is None


@pytest.mark.parametrize(
    ("allergen", "line"),
    [
        (Allergen.PEANUT, "satay sauce"),
        (Allergen.PEANUT, "50 g mixed nuts"),
        (Allergen.TREE_NUT, "2 tbsp pesto"),
        (Allergen.DAIRY, "1 tbsp ghee"),
        (Allergen.EGG, "2 tbsp mayonnaise"),
        (Allergen.GLUTEN, "1 tbsp soy sauce"),
        (Allergen.SOY, "1 tbsp tamari"),
        (Allergen.FISH, "1 tsp Worcestershire sauce"),
        (Allergen.SHELLFISH, "2 tbsp oyster sauce"),
        (Allergen.SESAME, "1 tbsp tahini"),
    ],
)
def test_finds_hidden_allergens(allergen, line):
    assert find_allergen(allergen, [line]) == line


@pytest.mark.parametrize(
    ("allergen", "line"),
    [
        (Allergen.DAIRY, "200 ml coconut milk"),
        (Allergen.DAIRY, "2 tbsp peanut butter"),
        (Allergen.TREE_NUT, "200 g chestnut mushrooms"),
        (Allergen.GLUTEN, "200 g rice noodles"),
        (Allergen.SHELLFISH, "200 g oyster mushrooms"),
    ],
)
def test_harmless_phrases_are_not_allergens(allergen, line):
    assert find_allergen(allergen, [line]) is None


def test_a_harmless_phrase_does_not_hide_a_real_allergen_on_the_same_line():
    line = "coconut milk or whole milk"

    assert find_allergen(Allergen.DAIRY, [line]) == line


@pytest.mark.parametrize(
    ("excluded", "line"),
    [
        ("nuts", "50 g walnuts"),
        ("tree nuts", "50 g walnuts"),
        ("peanuts", "2 tbsp satay sauce"),
        ("gluten", "200 g couscous"),
        ("soya", "280 g tofu"),
        ("dairy", "100 g feta"),
        ("seafood", "200 g prawns"),
        ("meat", "4 rashers bacon"),
        ("pork", "100 g chorizo"),
    ],
)
def test_excluding_a_food_group_covers_its_members(excluded, line):
    assert find_excluded(excluded, [line]) == line


@pytest.mark.parametrize(
    ("diet", "line", "allowed"),
    [
        (Diet.PESCATARIAN, "2 salmon fillets", True),
        (Diet.PESCATARIAN, "300 ml chicken stock", False),
        (Diet.VEGETARIAN, "2 salmon fillets", False),
        (Diet.VEGETARIAN, "3 eggs", True),
        (Diet.VEGAN, "3 eggs", False),
        (Diet.VEGAN, "1 tsp honey", False),
        (Diet.VEGAN, "200 ml coconut milk", True),
        (Diet.VEGAN, "200 g oyster mushrooms", True),
    ],
)
def test_diet_rules(diet, line, allowed):
    assert (find_forbidden_by_diet(diet, [line]) is None) is allowed


def test_looking_for_nothing_finds_nothing():
    assert find([], ["2 eggs"]) is None
