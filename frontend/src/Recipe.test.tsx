import type { ComponentProps } from "react";
import { fireEvent, render } from "@testing-library/react";
import Recipe from "./Recipe";

const show = (props: Partial<ComponentProps<typeof Recipe>>) =>
  render(
    <Recipe title="Soup" image="soup.jpg" ingredients={[]} {...props} />
  );

test("divides the recipe's calories by its servings", () => {
  const { getByText } = show({ calories: 1423, servings: 6 });

  expect(getByText("237 calories per serving")).toBeInTheDocument();
});

test("doesn't guess calories when the servings are missing", () => {
  const { getByText } = show({ calories: 1423, servings: 0 });

  expect(getByText("Calories not available")).toBeInTheDocument();
});

test("credits and links to the original recipe", () => {
  const { getByText } = show({ source: "Good Food", url: "https://example.com/soup" });

  expect(getByText("Full recipe at Good Food")).toHaveAttribute(
    "href",
    "https://example.com/soup"
  );
});

test("ignores links that aren't web addresses", () => {
  const { queryByRole } = show({ source: "Bad", url: "javascript:alert(1)" });

  expect(queryByRole("link")).toBeNull();
});

test("opens and closes an ingredient list that doesn't fit", () => {
  const height = vi
    .spyOn(Element.prototype, "scrollHeight", "get")
    .mockReturnValue(500);
  const { getByText } = show({ ingredients: [{ text: "salt" }, { text: "rice" }] });

  fireEvent.click(getByText("Show all 2 ingredients"));
  expect(getByText("Show fewer ingredients")).toHaveAttribute(
    "aria-expanded",
    "true"
  );
  fireEvent.click(getByText("Show fewer ingredients"));
  expect(getByText("Show all 2 ingredients")).toBeInTheDocument();

  height.mockRestore();
});
