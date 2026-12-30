import { loadEnv, type Plugin } from "vite";
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Used only by `npm run dev`: runs the server function locally at the same
// address it has when deployed.
const localApi = (): Plugin => ({
  name: "local-api",
  configureServer(server) {
    // The keys stay in this Node process. Vite only puts variables that start
    // with VITE_ into the browser code.
    Object.assign(process.env, loadEnv(server.config.mode, "..", "EDAMAM_"));

    server.middlewares.use("/api/recipes", async (req, res) => {
      const { handler } = await import("./netlify/functions/recipes.mjs");
      const { searchParams } = new URL(req.url ?? "/", "http://localhost");
      const result = await handler({
        httpMethod: req.method,
        queryStringParameters: Object.fromEntries(searchParams),
      });
      res.writeHead(result.statusCode, result.headers).end(result.body);
    });
  },
});

export default defineConfig({
  plugins: [react(), localApi()],
  server: { port: 3000, strictPort: true },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/setupTests.js",
    restoreMocks: true,
  },
});
