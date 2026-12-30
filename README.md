# My Foodie

A recipe search app built with React. Type in an ingredient or a dish, and it shows matching recipes with their ingredients, calories per serving, a photo and a link to the original, using the [Edamam Recipe Search API](https://developer.edamam.com/edamam-recipe-api).

![My Foodie showing search results for pasta](docs/screenshot.png)

## Features

- Search recipes by ingredient or dish
- See the ingredients, calories per serving and a photo for each recipe
- Follow a link to the full recipe on the site it came from
- Clear messages while loading, when nothing is found or when recipes can't be loaded
- Keeps the API key on the server, out of the browser
- Starts with a set of chicken recipes, so there is something to browse right away

## Built with

- React 19 and TypeScript in strict mode
- Vite
- CSS Modules
- A Netlify serverless function that calls the Edamam API
- Vitest and React Testing Library
- Oxlint

## Getting started

You need [Node.js](https://nodejs.org) 22 (22.22.2 or newer) or 24 (24.15 or newer), and an Edamam Recipe Search API ID and key.

1. Clone the project and install its dependencies:

   ```bash
   git clone https://github.com/ola20sarumi/my-foodie.git
   cd my-foodie/frontend
   npm ci
   ```

2. In the main `my-foodie` folder, copy `.env.example` to a new file called `.env`, and fill in your Edamam ID and key.

3. Start the app from the `frontend` folder:

   ```bash
   npm run dev
   ```

   It opens at http://localhost:3000.

## Tests and checks

Run these from the `frontend` folder:

```bash
npm test           # tests
npm run typecheck  # TypeScript
npm run lint       # common mistakes
```

The tests cover the app and the server function. They use fake API responses, so they don't need an API key.

## The meal-planning backend (in progress)

`backend/` is a Python FastAPI service that checks recipes against a user's filters and builds a meal plan. It currently uses 42 invented recipes, so it needs no API key. The app doesn't use it yet. [PLAN.md](PLAN.md) describes the next steps.

You need [uv](https://docs.astral.sh/uv/). Run these from the `backend` folder:

```bash
uv run uvicorn app.main:app   # then open http://127.0.0.1:8000/docs
uv run pytest                 # tests
uv run ruff check .           # common mistakes
uv run mypy app               # types
```

A recipe is only used if it passes every filter. If a recipe doesn't state something, such as its cooking time, that counts as "unknown" and the recipe is left out.

Allergy checks use recipe labels and ingredient names, and can miss things. Always read the full recipe and the food packaging.

## How the API key stays private

The app calls `/api/recipes`, a small server function in `frontend/netlify/functions/recipes.mjs`. The function adds the key, asks Edamam for recipes and sends back only the fields the app shows. `npm run dev` runs the same function locally.

## Deploying

`netlify.toml` has the build settings for [Netlify](https://www.netlify.com). Set `EDAMAM_APP_ID` and `EDAMAM_APP_KEY` as environment variables in the Netlify site settings.
