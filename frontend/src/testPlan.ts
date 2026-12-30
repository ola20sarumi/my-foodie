import type { Plan, PlannedRecipe } from "./api-types";

type Changes = Partial<Omit<PlannedRecipe, "recipe">> & {
  recipe?: Partial<PlannedRecipe["recipe"]>;
};

/** An invented recipe for tests. Pass only what the test cares about. */
export const plannedRecipe = ({ recipe, ...changes }: Changes = {}): PlannedRecipe => ({
  meal: null,
  calories_per_serving: 501,
  protein_per_serving_g: 20,
  checks: [],
  recipe: {
    id: "1",
    title: "Soup",
    meals: ["dinner"],
    cuisine: null,
    servings: 2,
    total_calories: 1002,
    total_protein_g: 40,
    minutes: 20,
    diets: [],
    free_from: [],
    ingredients: ["2 leeks"],
    image: null,
    publisher: null,
    url: null,
    ...recipe,
  },
  ...changes,
});

export const plan = (changes: Partial<Plan> = {}): Plan => ({
  source: "demo",
  requested: 4,
  recipes: [plannedRecipe()],
  candidates_checked: 42,
  removed_by: [],
  messages: [],
  ...changes,
});
