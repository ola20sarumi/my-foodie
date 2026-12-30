import React, { useEffect, useState } from "react";
import "./App.css";
import Recipe from "./Recipe";

function App() {
  const [recipes, setRecipes] = useState([]);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState(`chicken`);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let ignore = false;

    const getRecipes = async () => {
      try {
        const response = await fetch(
          `/api/recipes?q=${encodeURIComponent(query)}`
        );
        if (!response.ok) throw new Error("Request failed");
        const data = await response.json();
        if (ignore) return;
        setRecipes(data.hits);
        setMessage(data.hits.length ? "" : `No recipes found for "${query}".`);
      } catch (error) {
        if (ignore) return;
        setRecipes([]);
        setMessage("Sorry, recipes couldn't be loaded. Please try again later.");
      }
    };

    getRecipes();

    // Ignore a slow response if a newer search has started.
    return () => {
      ignore = true;
    };
  }, [query]);

  const updateSearch = (e) => {
    setSearch(e.target.value);
  };

  const getSearch = (e) => {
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
          maxLength="100"
        />
        <button className="search-button" type="submit">
          Search
        </button>
      </form>
      {message && (
        <p className="message" role="status">
          {message}
        </p>
      )}
      <div className="recipes">
        {recipes.map((recipe) => (
          <Recipe
            key={recipe.recipe.uri}
            title={recipe.recipe.label}
            calories={recipe.recipe.calories}
            image={recipe.recipe.image}
            ingredients={recipe.recipe.ingredients}
          />
        ))}
      </div>
    </div>
  );
}

export default App;
