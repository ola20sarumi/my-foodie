import { act, fireEvent, render, screen } from "@testing-library/react";
import App from "./App";
import { plan, plannedRecipe } from "./testPlan";

const fetchMock = vi.fn();

const answer = (status: number, body: unknown) =>
  Promise.resolve(new Response(JSON.stringify(body), { status }));

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
const tick = (label: string) => fireEvent.click(screen.getByLabelText(label));
const submit = () => fireEvent.click(screen.getByText("Make my plan"));
const sentFilters = () => JSON.parse(fetchMock.mock.lastCall?.[1].body);

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
  fetchMock.mockReset().mockImplementation(() => answer(200, plan()));
});

afterEach(() => {
  vi.unstubAllGlobals();
});

test("waits for the user before searching", () => {
  render(<App />);

  expect(fetchMock).not.toHaveBeenCalled();
});

test("sends every filter to the backend", async () => {
  render(<App />);
  type("Dish or ingredient", " mac & cheese, leeks ,");
  type("Recipes", "3");
  tick("dinner");
  tick("breakfast");
  tick("vegetarian");
  tick("peanut");
  tick("tree nut");
  type("Ingredients to avoid", "mushrooms");
  type("Most minutes", "30");
  type("Most calories per serving", "600");
  type("Least protein per serving (g)", "20");
  tick("middle eastern");
  submit();
  await screen.findByText("Soup");

  expect(fetchMock.mock.lastCall?.[0]).toBe("/api/plans");
  expect(sentFilters()).toEqual({
    search_terms: ["mac & cheese", "leeks"],
    recipe_count: 3,
    meals: ["breakfast", "dinner"],
    diets: ["vegetarian"],
    allergens: ["peanut", "tree nut"],
    excluded_ingredients: ["mushrooms"],
    max_calories_per_serving: 600,
    min_protein_per_serving_g: 20,
    max_minutes: 30,
    cuisines: ["middle eastern"],
  });
});

test("sends empty filters as no preference", async () => {
  render(<App />);
  submit();
  await screen.findByText("Soup");

  expect(sentFilters()).toEqual({
    search_terms: [],
    recipe_count: 4,
    meals: [],
    diets: [],
    allergens: [],
    excluded_ingredients: [],
    max_calories_per_serving: null,
    min_protein_per_serving_g: null,
    max_minutes: null,
    cuisines: [],
  });
});

test("clears the filters", async () => {
  render(<App />);
  tick("peanut");
  type("Most minutes", "30");
  fireEvent.click(screen.getByText("Clear"));
  submit();
  await screen.findByText("Soup");

  expect(sentFilters()).toMatchObject({ allergens: [], max_minutes: null });
});

test("shows a loading message until the plan arrives", async () => {
  render(<App />);
  submit();

  expect(screen.getByText("Making your plan…")).toBeInTheDocument();
  await screen.findByText("Soup");
  expect(screen.queryByText("Making your plan…")).not.toBeInTheDocument();
});

test("shows the backend's messages, such as the allergy warning", async () => {
  fetchMock.mockImplementation(() =>
    answer(200, plan({ recipes: [], messages: ["No recipes fit.", "Read the packaging."] }))
  );
  render(<App />);
  submit();

  expect(await screen.findByText("No recipes fit.")).toBeInTheDocument();
  expect(screen.getByText("Read the packaging.")).toBeInTheDocument();
});

test("says when the recipes are invented, without crediting Edamam", async () => {
  render(<App />);
  submit();

  expect(await screen.findByText(/recipes are invented/)).toBeInTheDocument();
  expect(screen.queryByAltText("Powered by Edamam")).toBeNull();
});

test("credits Edamam for its recipes", async () => {
  fetchMock.mockImplementation(() => answer(200, plan({ source: "edamam" })));
  render(<App />);
  submit();

  const badge = await screen.findByAltText("Powered by Edamam");
  expect(badge.closest("a")).toHaveAttribute("href", "https://developer.edamam.com");
  expect(screen.queryByText(/recipes are invented/)).toBeNull();
});

test.each([
  ["the backend's own message", () => answer(503, { detail: "Please wait." }), "Please wait."],
  ["refused filters", () => answer(422, { detail: [] }), /weren't accepted/],
  ["an unexpected failure", () => answer(500, { detail: "secret" }), /couldn't be made/],
  [
    "a failure that isn't JSON",
    () => Promise.resolve(new Response("<html>", { status: 502 })),
    /couldn't be made/,
  ],
  ["no connection", () => Promise.reject(new TypeError("offline")), /couldn't be made/],
  [
    "a plan that can't be read",
    () => Promise.resolve(new Response("<html>")),
    /something went wrong/,
  ],
])("explains %s", async (_name, reply, message) => {
  fetchMock.mockImplementation(reply);
  render(<App />);
  submit();

  expect(await screen.findByText(message)).toBeInTheDocument();
});

test("ignores a slow plan when a newer one was asked for", async () => {
  const replies: ((response: Response) => void)[] = [];
  fetchMock.mockImplementation(() => new Promise((resolve) => replies.push(resolve)));
  render(<App />);
  submit();
  submit();

  const titled = (title: string) =>
    new Response(JSON.stringify(plan({ recipes: [plannedRecipe({ recipe: { title } })] })));
  await act(async () => replies[1]?.(titled("New")));
  await act(async () => replies[0]?.(titled("Old")));

  expect(screen.getByText("New")).toBeInTheDocument();
  expect(screen.queryByText("Old")).toBeNull();
});
