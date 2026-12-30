import React from "react";
import style from "./recipe.module.css";

const Recipe = ({ title, calories, servings, image, ingredients, source, url }) => {
  // Edamam gives calories for the whole recipe, not for one serving.
  const caloriesText =
    calories >= 0 && servings > 0
      ? `${Math.round(calories / servings)} calories per serving`
      : "Calories not available";

  return (
    <div className={style.recipe}>
      <h1>{title}</h1>
      <ol>
        {ingredients.map((ingredient, index) => (
          <li key={index}>{ingredient.text}</li>
        ))}
      </ol>
      <p className={style.calories}>{caloriesText}</p>
      <img className={style.image} src={image} alt={title} />
      {/^https?:\/\//.test(url) && (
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
