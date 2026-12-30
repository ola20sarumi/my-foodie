import { useEffect, useRef, useState } from "react";
import "./App.css";
import { getPlan, PlanError } from "./api";
import type { Filters, Plan } from "./api-types";
import FilterForm from "./FilterForm";
import Recipe from "./Recipe";
import edamamBadge from "./edamam-badge.svg";

type State =
  | { name: "start" }
  | { name: "loading" }
  | { name: "failed"; message: string }
  | { name: "ready"; plan: Plan };

function App() {
  const [state, setState] = useState<State>({ name: "start" });
  const request = useRef<AbortController | null>(null);

  useEffect(() => () => request.current?.abort(), []);

  const makePlan = async (filters: Filters) => {
    // A newer request replaces an older one that is still running.
    request.current?.abort();
    const current = new AbortController();
    request.current = current;
    setState({ name: "loading" });
    let next: State;
    try {
      next = { name: "ready", plan: await getPlan(filters, current.signal) };
    } catch (error) {
      const message =
        error instanceof PlanError ? error.message : "Sorry, something went wrong.";
      next = { name: "failed", message };
    }
    if (!current.signal.aborted) setState(next);
  };

  const plan = state.name === "ready" ? state.plan : null;

  return (
    <div className="App">
      <header className="header">
        <h1>My Foodie</h1>
      </header>
      <main>
        <FilterForm onSubmit={makePlan} />
        <div role="status">
          {state.name === "loading" && <p className="message">Making your plan…</p>}
          {state.name === "failed" && <p className="message">{state.message}</p>}
          {plan?.messages.map((message) => (
            <p className="message" key={message}>
              {message}
            </p>
          ))}
          {plan?.source === "demo" && (
            <p className="message">Demo data: these recipes are invented.</p>
          )}
        </div>
        {plan?.source === "edamam" && (
          <div className="credit">
            <a href="https://developer.edamam.com">
              <img src={edamamBadge} alt="Powered by Edamam" width="200" />
            </a>
          </div>
        )}
        <div className="recipes">
          {plan?.recipes.map((planned) => (
            <Recipe key={planned.recipe.id} {...planned} />
          ))}
        </div>
      </main>
    </div>
  );
}

export default App;
