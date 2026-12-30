import { useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import "./App.css";
import Recipe from "./Recipe";
import type { RecipesResponse } from "./types";
import edamamBadge from "./edamam-badge.svg";

function App() {
  const [recipes, setRecipes] = useState<RecipesResponse["hits"]>([]);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState(`chicken`);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let ignore = false;

    const getRecipes = async () => {
      setLoading(true);
      setRecipes([]);
      setMessage("");
      try {
        const response = await fetch(
          `/api/recipes?q=${encodeURIComponent(query)}`
        );
        if (!response.ok) throw new Error("Request failed");
        const data: RecipesResponse = await response.json();
        if (ignore) return;
        setRecipes(data.hits);
        setMessage(data.hits.length ? "" : `No recipes found for "${query}".`);
      } catch {
        if (ignore) return;
        setMessage("Sorry, recipes couldn't be loaded. Please try again later.");
      }
      setLoading(false);
    };

    getRecipes();

    // Ignore a slow response if a newer search has started.
    return () => {
      ignore = true;
    };
  }, [query]);

  const updateSearch = (e: ChangeEvent<HTMLInputElement>) => {
    setSearch(e.target.value);
  };

  const getSearch = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!search.trim()) return;
    setQuery(search.trim());
    setSearch(``);
  };
  return (
    <div className="App">
      <form onSubmit={getSearch} className="search-form">
        <input
          className="search-bar"
          type="text"
          value={search}
          onChange={updateSearch}
          maxLength={100}
        />
        <button className="search-button" type="submit">
          Search
        </button>
      </form>
      <div className="credit">
        <a href="https://developer.edamam.com">
          <img src={edamamBadge} alt="Powered by Edamam" width="200" />
        </a>
      </div>
      <div role="status">
        {(loading || message) && (
          <p className="message">{loading ? "Loading recipes…" : message}</p>
        )}
      </div>
      <div className="recipes">
        {recipes.map((recipe) => (
          <Recipe
            key={recipe.recipe.uri}
            title={recipe.recipe.label}
            calories={recipe.recipe.calories}
            servings={recipe.recipe.servings}
            image={recipe.recipe.image}
            source={recipe.recipe.source}
            url={recipe.recipe.url}
            ingredients={recipe.recipe.ingredients}
          />
        ))}
      </div>
    </div>
  );
}

export default App;
