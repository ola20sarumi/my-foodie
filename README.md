# My Foodie

A meal planner built with React and Python. Choose your meals, diet, allergies and limits, and it makes a plan where every recipe has been checked against every filter. It works straight away with invented demo recipes, or with real ones from the [Edamam Recipe Search API](https://developer.edamam.com/edamam-recipe-api).

I started it in 2020 as a small React recipe search. The next step is to let people type what they want in their own words. See [PLAN.md](PLAN.md).

![My Foodie showing a plan of vegetarian dinners made from invented recipes](docs/screenshot.png)

## Features

- Filter by dish, meal, diet, allergies, cuisine, time, calories and protein
- See why each recipe fits
- Get a clear reason when too few recipes match
- Follow a link to the full recipe on the site it came from
- Runs in demo mode with no account, key or cost

## How it works

1. The React app sends the filters to the Python backend.
2. The backend gets candidate recipes, either invented ones or from Edamam.
3. Ordinary code checks each recipe against each filter. Edamam's own filtering isn't trusted: asked for at least 20 g of protein, it sometimes returns 19.9 g.
4. The planner picks from the recipes that pass, and varies the cuisines.

If a recipe doesn't state something, such as its cooking time, that counts as "unknown" and the recipe is left out.

**Allergies:** the checks use recipe labels and ingredient names, and can miss things. Always read the full recipe and the food packaging.

## Built with

- **Frontend:** React 19, TypeScript in strict mode, Vite, CSS Modules
- **Backend:** Python, FastAPI, Pydantic
- **Tests and checks:** pytest, Vitest, React Testing Library, Ruff, mypy, Oxlint

## Getting started

You need [Node.js](https://nodejs.org) 22 (22.22.2 or newer) or 24 (24.15 or newer), and [uv](https://docs.astral.sh/uv/), which also installs Python for you.

1. Get the code:

   ```bash
   git clone https://github.com/ola20sarumi/my-foodie.git
   cd my-foodie
   ```

2. Start the backend:

   ```bash
   cd backend
   uv run uvicorn app.main:app
   ```

3. In a second terminal, start the frontend from the main folder:

   ```bash
   cd frontend
   npm ci
   npm run dev
   ```

4. Open http://localhost:3000. The backend's own documentation is at http://127.0.0.1:8000/docs.

### Using real recipes

1. In the main folder, copy `.env.example` to a new file called `.env`.
2. Fill in your Edamam ID and key, and set `RECIPE_SOURCE=edamam`.
3. Restart the backend.

The backend makes at most 8 calls to Edamam a minute, to stay under the limit of its cheapest plan. A plan uses 1 to 3 calls. Edamam's rules don't allow results to be stored, so nothing is saved.

## Tests and checks

None of these need a key or call Edamam.

```bash
# In backend/
uv run pytest
uv run ruff check .
uv run mypy app

# In frontend/
npm test
npm run typecheck
npm run lint
```

### Changing the API

The frontend's types are generated from the backend, so the two can't disagree. After changing the API, run:

```bash
# In backend/
uv run python -m app.export_schema

# In frontend/
npm run types
```

## How the API key stays private

Only the backend reads the key, and the browser only ever talks to the backend. The key is sent to Edamam in a header instead of the web address, because addresses often end up in logs. Tests check that it never appears in an address, a reply or a log.
