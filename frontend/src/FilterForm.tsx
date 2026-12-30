import type { FormEvent } from "react";
import type { Allergen, Cuisine, Diet, Filters, Meal } from "./api-types";
import style from "./filterForm.module.css";

const MEALS: Meal[] = ["breakfast", "lunch", "dinner", "snack"];
const DIETS: Diet[] = ["vegetarian", "vegan", "pescatarian"];
const ALLERGENS: Allergen[] = [
  "peanut",
  "tree nut",
  "dairy",
  "egg",
  "gluten",
  "soy",
  "fish",
  "shellfish",
  "sesame",
];
const CUISINES: Cuisine[] = [
  "american",
  "british",
  "chinese",
  "french",
  "greek",
  "indian",
  "italian",
  "japanese",
  "korean",
  "mediterranean",
  "mexican",
  "middle eastern",
  "nordic",
  "south east asian",
];

const splitList = (text: string) =>
  text
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);

function readFilters(form: HTMLFormElement): Filters {
  const data = new FormData(form);
  const text = (name: string) => String(data.get(name) ?? "");
  const number = (name: string) => (text(name) === "" ? null : Number(text(name)));
  const chosen = <T extends string>(name: string, options: T[]) =>
    options.filter((option) => data.getAll(name).includes(option));

  return {
    search_terms: splitList(text("search")),
    recipe_count: number("count"),
    meals: chosen("meals", MEALS),
    diets: chosen("diets", DIETS),
    allergens: chosen("allergens", ALLERGENS),
    excluded_ingredients: splitList(text("excluded")),
    max_calories_per_serving: number("calories"),
    min_protein_per_serving_g: number("protein"),
    max_minutes: number("minutes"),
    cuisines: chosen("cuisines", CUISINES),
  };
}

type ChoicesProps = { legend: string; name: string; options: string[] };

const Choices = ({ legend, name, options }: ChoicesProps) => (
  <fieldset className={style.choices}>
    <legend>{legend}</legend>
    {options.map((option) => (
      <label key={option}>
        <input type="checkbox" name={name} value={option} />
        {option}
      </label>
    ))}
  </fieldset>
);

type NumberProps = {
  label: string;
  name: string;
  min: number;
  max: number;
  initial?: number;
};

const NumberField = ({ label, name, min, max, initial }: NumberProps) => (
  <label className={style.field}>
    {label}
    <input type="number" name={name} min={min} max={max} defaultValue={initial} />
  </label>
);

type FilterFormProps = { onSubmit: (filters: Filters) => void };

const FilterForm = ({ onSubmit }: FilterFormProps) => {
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmit(readFilters(event.currentTarget));
  };

  return (
    <form className={style.form} onSubmit={submit}>
      <div className={style.fields}>
        <label className={`${style.field} ${style.wide}`}>
          Dish or ingredient
          <input type="text" name="search" maxLength={100} placeholder="pasta, lentils" />
        </label>
        <NumberField label="Recipes" name="count" min={1} max={14} initial={4} />
      </div>
      <Choices legend="Meals" name="meals" options={MEALS} />
      <Choices legend="Diet" name="diets" options={DIETS} />
      <Choices legend="Allergies" name="allergens" options={ALLERGENS} />
      <div className={style.fields}>
        <label className={`${style.field} ${style.wide}`}>
          Ingredients to avoid
          <input
            type="text"
            name="excluded"
            maxLength={200}
            placeholder="mushrooms, coriander"
          />
        </label>
        <NumberField label="Most minutes" name="minutes" min={1} max={1440} />
        <NumberField label="Most calories per serving" name="calories" min={1} max={5000} />
        <NumberField label="Least protein per serving (g)" name="protein" min={0} max={300} />
      </div>
      <details className={style.more}>
        <summary>Cuisines</summary>
        <Choices legend="Only these cuisines" name="cuisines" options={CUISINES} />
      </details>
      <div className={style.buttons}>
        <button type="submit" className={style.submit}>
          Make my plan
        </button>
        <button type="reset" className={style.reset}>
          Clear
        </button>
      </div>
    </form>
  );
};

export default FilterForm;
