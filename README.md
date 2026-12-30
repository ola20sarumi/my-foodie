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

- React 16 with hooks (`useState`, `useEffect`)
- CSS Modules
- A Netlify serverless function that calls the Edamam API
- Create React App
- Jest and React Testing Library

## Getting started

You need [Node.js](https://nodejs.org) and an Edamam Recipe Search API ID and key.

1. Clone the project and install its dependencies:

   ```bash
   git clone https://github.com/ola20sarumi/my-foodie.git
   cd my-foodie
   npm ci
   ```

2. Copy `.env.example` to a new file called `.env`, and fill in your Edamam ID and key.

3. Start the app:

   ```bash
   npm start
   ```

   It opens at http://localhost:3000.

**On Node 17 or newer**, this version of Create React App needs an extra setting before `npm start` or `npm run build`:

```bash
# macOS, Linux or Git Bash
export NODE_OPTIONS=--openssl-legacy-provider

# Windows PowerShell
$env:NODE_OPTIONS="--openssl-legacy-provider"
```

## Tests

```bash
npm test
```

The tests cover the app and the server function. They use fake API responses, so they don't need an API key.

## How the API key stays private

The app calls `/api/recipes`, a small server function in `netlify/functions/recipes.js`. The function adds the key, asks Edamam for recipes and sends back only the fields the app shows. `npm start` runs the same function locally.

## Deploying

`netlify.toml` has the build settings for [Netlify](https://www.netlify.com). Set `EDAMAM_APP_ID` and `EDAMAM_APP_KEY` as environment variables in the Netlify site settings.
