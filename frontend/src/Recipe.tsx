import { useEffect, useRef, useState } from "react";
import type { PlannedRecipe } from "./api-types";
import style from "./recipe.module.css";
import placeholder from "./plate.svg";

const Recipe = ({ meal, recipe, calories_per_serving, checks }: PlannedRecipe) => {
  const { title, ingredients, minutes, image, publisher, url } = recipe;
  const listRef = useRef<HTMLOListElement>(null);
  const [expanded, setExpanded] = useState(false);
  const [listIsCut, setListIsCut] = useState(false);

  // On phones the cards have a fixed height, so a long list may not fit.
  useEffect(() => {
    if (expanded) return;
    const checkList = () => {
      const list = listRef.current;
      if (!list) return;
      setListIsCut(list.scrollHeight > list.clientHeight + 1);
    };
    checkList();
    window.addEventListener("resize", checkList);
    return () => window.removeEventListener("resize", checkList);
  }, [expanded, ingredients]);

  const facts = [
    calories_per_serving === null
      ? "Calories not available"
      : `${Math.round(calories_per_serving)} calories per serving`,
  ];
  if (minutes) facts.push(`${Math.round(minutes)} min`);

  return (
    <article className={`${style.recipe} ${expanded ? style.expanded : ""}`}>
      {meal && <p className={style.meal}>{meal}</p>}
      <h2>{title}</h2>
      <ol ref={listRef}>
        {ingredients.map((ingredient, index) => (
          <li key={index}>{ingredient}</li>
        ))}
      </ol>
      {listIsCut && (
        <button
          type="button"
          className={style.toggle}
          aria-expanded={expanded}
          onClick={() => setExpanded(!expanded)}
        >
          {expanded
            ? "Show fewer ingredients"
            : `Show all ${ingredients.length} ingredients`}
        </button>
      )}
      <p className={style.facts}>{facts.join(" · ")}</p>
      <img className={style.image} src={image ?? placeholder} alt={image ? title : ""} />
      {/^https?:\/\//.test(url ?? "") && (
        <a
          className={style.source}
          href={url ?? undefined}
          target="_blank"
          rel="noopener noreferrer"
        >
          Full recipe at {publisher || "the original site"}
        </a>
      )}
      {checks.length > 0 && (
        <details className={style.checks}>
          <summary>Why this fits</summary>
          <ul>
            {checks.map((check) => (
              <li key={check.filter}>
                <strong>{check.filter.replaceAll("_", " ")}</strong>: {check.reason}
              </li>
            ))}
          </ul>
        </details>
      )}
    </article>
  );
};

export default Recipe;
