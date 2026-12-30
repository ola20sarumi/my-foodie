import { fireEvent, render } from "@testing-library/react";
import Recipe from "./Recipe";
import { plannedRecipe } from "./testPlan";

const show = (changes: Parameters<typeof plannedRecipe>[0]) =>
  render(<Recipe {...plannedRecipe(changes)} />);

test("shows the meal, calories and time", () => {
  const { getByText } = show({ meal: "dinner", calories_per_serving: 237.2 });

  expect(getByText("dinner")).toBeInTheDocument();
  expect(getByText("237 calories per serving · 20 min")).toBeInTheDocument();
});

test("doesn't guess calories or time when they are missing", () => {
  const { getByText } = show({ calories_per_serving: null, recipe: { minutes: null } });

  expect(getByText("Calories not available")).toBeInTheDocument();
});

test("credits and links to the original recipe", () => {
  const { getByText } = show({
    recipe: { publisher: "Good Food", url: "https://example.com/soup" },
  });

  expect(getByText("Full recipe at Good Food")).toHaveAttribute(
    "href",
    "https://example.com/soup"
  );
});

test("ignores links that aren't web addresses", () => {
  const { queryByRole } = show({
    recipe: { publisher: "Bad", url: "javascript:alert(1)" },
  });

  expect(queryByRole("link")).toBeNull();
});

test("describes a photo, but not the placeholder drawing", () => {
  const photo = show({ recipe: { image: "soup.jpg" } });
  expect(photo.getByAltText("Soup")).toHaveAttribute("src", "soup.jpg");
  photo.unmount();

  expect(show({}).queryByRole("img")).toBeNull();
});

test("explains why the recipe fits", () => {
  const { getByText } = show({
    checks: [
      { filter: "max_minutes", status: "pass", reason: "20 minutes, limit 30" },
    ],
  });

  expect(getByText("max minutes").closest("li")).toHaveTextContent(
    "max minutes: 20 minutes, limit 30"
  );
});

test("opens and closes an ingredient list that doesn't fit", () => {
  const height = vi
    .spyOn(Element.prototype, "scrollHeight", "get")
    .mockReturnValue(500);
  const { getByText } = show({ recipe: { ingredients: ["salt", "rice"] } });

  fireEvent.click(getByText("Show all 2 ingredients"));
  expect(getByText("Show fewer ingredients")).toHaveAttribute(
    "aria-expanded",
    "true"
  );
  fireEvent.click(getByText("Show fewer ingredients"));
  expect(getByText("Show all 2 ingredients")).toBeInTheDocument();

  height.mockRestore();
});
