import { render, fireEvent } from "@testing-library/react";
import App from "./App";
import type { RecipesResponse } from "./types";

const recipe = (id: number, label: string, ingredient: string) => ({
  recipe: {
    uri: `recipe_${id}`,
    label,
    calories: 1001,
    servings: 2,
    image: `${id}.jpg`,
    ingredients: [{ text: ingredient }],
  },
});

// Two chicken recipes share a title, as happens in real API results.
const results: Record<string, RecipesResponse["hits"]> = {
  chicken: [
    recipe(1, "Teriyaki Chicken", "2 chicken thighs"),
    recipe(2, "Teriyaki Chicken", "1 whole chicken"),
  ],
  pasta: [recipe(3, "Homemade Pasta", "2 cups flour")],
};

const fetchMock = vi.fn();

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
  fetchMock.mockReset().mockImplementation((url: string) => {
    const query = new URL(url, "http://localhost").searchParams.get("q");
    return Promise.resolve({
      ok: true,
      json: () => Promise.resolve({ hits: results[query ?? ""] ?? [] }),
    });
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

test("shows chicken recipes when the app opens", async () => {
  const { findAllByText, getAllByAltText, getAllByText, getByText } = render(<App />);

  expect(await findAllByText("Teriyaki Chicken")).toHaveLength(2);
  expect(getByText("2 chicken thighs")).toBeInTheDocument();
  expect(getAllByText("501 calories per serving")).toHaveLength(2);
  expect(getAllByAltText("Teriyaki Chicken")).toHaveLength(2);
});

test("replaces the old recipes with the new search results", async () => {
  const { findAllByText, findByText, getByRole, getByText, queryByText } = render(
    <App />
  );
  await findAllByText("Teriyaki Chicken");

  fireEvent.change(getByRole("textbox"), { target: { value: "pasta" } });
  fireEvent.click(getByText("Search"));

  expect(await findByText("Homemade Pasta")).toBeInTheDocument();
  expect(getByText("2 cups flour")).toBeInTheDocument();
  expect(queryByText("Teriyaki Chicken")).not.toBeInTheDocument();
  expect(getByRole("textbox")).toHaveValue("");
});

test("shows a message when recipes can't be loaded", async () => {
  fetchMock.mockResolvedValue({ ok: false, status: 502 });
  const { findByText } = render(<App />);

  expect(await findByText(/couldn't be loaded/)).toBeInTheDocument();
});

test("shows a loading message until recipes arrive", async () => {
  const { findAllByText, getByText, queryByText } = render(<App />);

  expect(getByText("Loading recipes…")).toBeInTheDocument();
  await findAllByText("Teriyaki Chicken");
  expect(queryByText("Loading recipes…")).not.toBeInTheDocument();
});

test("says so when nothing is found", async () => {
  fetchMock.mockResolvedValue({
    ok: true,
    json: () => Promise.resolve({ hits: [] }),
  });
  const { findByText } = render(<App />);

  expect(await findByText('No recipes found for "chicken".')).toBeInTheDocument();
});

test("sends special characters in a search correctly", async () => {
  const { findAllByText, findByText, getByRole, getByText } = render(<App />);
  await findAllByText("Teriyaki Chicken");

  fireEvent.change(getByRole("textbox"), { target: { value: "mac & cheese" } });
  fireEvent.click(getByText("Search"));

  await findByText('No recipes found for "mac & cheese".');
  expect(fetchMock).toHaveBeenLastCalledWith(
    "/api/recipes?q=mac%20%26%20cheese"
  );
});

test("shows the Edamam credit", async () => {
  const { findAllByText, getByAltText } = render(<App />);
  await findAllByText("Teriyaki Chicken");

  expect(getByAltText("Powered by Edamam").closest("a")).toHaveAttribute(
    "href",
    "https://developer.edamam.com"
  );
});
