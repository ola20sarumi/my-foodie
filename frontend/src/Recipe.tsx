import { useEffect, useRef, useState } from "react";
import style from "./recipe.module.css";
import type { RecipeData } from "./types";

type RecipeProps = Omit<RecipeData, "uri" | "label"> & { title: string };

const Recipe = ({ title, calories, servings, image, ingredients, source, url }: RecipeProps) => {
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

  // Edamam gives calories for the whole recipe, not for one serving.
  const caloriesText =
    calories !== undefined && servings
      ? `${Math.round(calories / servings)} calories per serving`
      : "Calories not available";

  return (
    <div className={`${style.recipe} ${expanded ? style.expanded : ""}`}>
      <h1>{title}</h1>
      <ol ref={listRef}>
        {ingredients.map((ingredient, index) => (
          <li key={index}>{ingredient.text}</li>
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
      <p className={style.calories}>{caloriesText}</p>
      <img className={style.image} src={image} alt={title} />
      {/^https?:\/\//.test(url ?? "") && (
        <a
          className={style.source}
          href={url}
          target="_blank"
          rel="noopener noreferrer"
        >
          Full recipe at {source || "the original site"}
        </a>
      )}
    </div>
  );
};

export default Recipe;
