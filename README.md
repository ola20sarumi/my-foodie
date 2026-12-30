# My Foodie

A recipe search app built with React. Type in an ingredient or a dish, and it shows matching recipes with their ingredients, calories and a photo, using the [Edamam Recipe Search API](https://developer.edamam.com/edamam-recipe-api).

![My Foodie showing search results for pasta](docs/screenshot.png)

## Features

- Search recipes by ingredient or dish
- See the ingredient list, total calories and a photo for each recipe
- Starts with a set of chicken recipes, so there is something to browse right away

## Built with

- React 16 with hooks (`useState`, `useEffect`)
- CSS Modules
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

The tests use a fake API response, so they don't need an API key.

## A note on the API key

`.env` keeps the key out of the repository, but Create React App still includes it in the built JavaScript. A public deployment should call Edamam through a small server function that holds the key.
