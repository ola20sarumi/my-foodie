// The parts of a recipe that /api/recipes returns. Values Edamam may leave
// out are optional, so the code has to handle them being missing.
export interface RecipeData {
  uri: string;
  label: string;
  calories?: number;
  servings?: number;
  image: string;
  source?: string;
  url?: string;
  ingredients: { text: string }[];
}

export interface RecipesResponse {
  hits: { recipe: RecipeData }[];
}
