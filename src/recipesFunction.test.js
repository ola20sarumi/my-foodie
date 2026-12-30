import { handler } from "../netlify/functions/recipes";

const originalFetch = global.fetch;
const originalEnv = process.env;
const search = (q) =>
  handler({ httpMethod: "GET", queryStringParameters: { q } });

beforeEach(() => {
  jest.spyOn(console, "error").mockImplementation(() => {});
  process.env = {
    ...originalEnv,
    EDAMAM_APP_ID: "test-id",
    EDAMAM_APP_KEY: "test-key",
  };
  global.fetch = jest.fn();
});

afterEach(() => {
  global.fetch = originalFetch;
  process.env = originalEnv;
  jest.restoreAllMocks();
});

test("returns recipes without exposing the API key", async () => {
  global.fetch.mockResolvedValue({
    ok: true,
    json: async () => ({
      _links: { next: { href: "https://example.com?app_key=test-key" } },
      hits: [
        {
          recipe: {
            uri: "recipe_1",
            label: "Mac & Cheese",
            calories: 500,
            yield: 4,
            image: "1.jpg",
            ingredients: [{ text: "pasta", weight: 100 }],
            source: "Good Food",
            url: "https://example.com/mac",
            totalTime: 20,
          },
        },
      ],
    }),
  });

  const result = await search("mac & cheese");

  const sent = new URL(global.fetch.mock.calls[0][0]).searchParams;
  expect(sent.get("q")).toBe("mac & cheese");
  expect(sent.get("app_key")).toBe("test-key");
  expect(result.statusCode).toBe(200);
  expect(result.body).not.toContain("test-key");
  expect(JSON.parse(result.body).hits[0].recipe).toEqual({
    uri: "recipe_1",
    label: "Mac & Cheese",
    calories: 500,
    servings: 4,
    image: "1.jpg",
    source: "Good Food",
    url: "https://example.com/mac",
    ingredients: [{ text: "pasta" }],
  });
});

test("rejects empty and very long searches without calling Edamam", async () => {
  expect((await search("  ")).statusCode).toBe(400);
  expect((await search("a".repeat(101))).statusCode).toBe(400);
  expect(global.fetch).not.toHaveBeenCalled();
});

test("hides the details when Edamam fails", async () => {
  global.fetch.mockRejectedValue(new Error("failed: app_key=test-key"));

  const result = await search("pasta");

  expect(result.statusCode).toBe(502);
  expect(result.body).not.toContain("test-key");
});
