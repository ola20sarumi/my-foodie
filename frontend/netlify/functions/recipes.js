// Calls Edamam on behalf of the app, so the API key never reaches the browser.
const EDAMAM_URL = "https://api.edamam.com/api/recipes/v2";
const MAX_QUERY_LENGTH = 100;

const reply = (statusCode, body) => ({
  statusCode,
  headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  body: JSON.stringify(body),
});

exports.handler = async (event) => {
  if (event.httpMethod !== "GET") {
    return reply(405, { error: "Only GET requests are allowed." });
  }

  const query = ((event.queryStringParameters || {}).q || "").trim();
  if (!query || query.length > MAX_QUERY_LENGTH) {
    return reply(400, {
      error: `Enter a search of 1 to ${MAX_QUERY_LENGTH} characters.`,
    });
  }

  const { EDAMAM_APP_ID, EDAMAM_APP_KEY } = process.env;
  if (!EDAMAM_APP_ID || !EDAMAM_APP_KEY) {
    console.error("EDAMAM_APP_ID or EDAMAM_APP_KEY is not set.");
    return reply(500, { error: "The recipe service is not set up." });
  }

  try {
    const params = new URLSearchParams({
      type: "public",
      q: query,
      app_id: EDAMAM_APP_ID,
      app_key: EDAMAM_APP_KEY,
    });
    const response = await fetch(`${EDAMAM_URL}?${params}`);
    if (!response.ok) {
      console.error(`Edamam returned ${response.status}.`);
      return reply(502, { error: "The recipe service is unavailable." });
    }
    const data = await response.json();

    // Send only what the app shows. Edamam's full response includes a
    // "next page" link that contains the API key.
    const hits = data.hits.map(({ recipe }) => ({
      recipe: {
        uri: recipe.uri,
        label: recipe.label,
        calories: recipe.calories,
        servings: recipe.yield,
        image: recipe.image,
        source: recipe.source,
        url: recipe.url,
        ingredients: recipe.ingredients.map(({ text }) => ({ text })),
      },
    }));
    return reply(200, { hits });
  } catch (error) {
    console.error("Could not get recipes from Edamam.");
    return reply(502, { error: "The recipe service is unavailable." });
  }
};
