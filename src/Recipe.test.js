import React from "react";
import { render } from "@testing-library/react";
import Recipe from "./Recipe";

const show = (props) =>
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
