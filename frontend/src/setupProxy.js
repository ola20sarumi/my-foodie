// Used only by `npm start`: runs the server function locally at the same
// address it has when deployed.
const { handler } = require("../netlify/functions/recipes");

module.exports = (app) => {
  app.use("/api/recipes", async (req, res) => {
    const result = await handler({
      httpMethod: req.method,
      queryStringParameters: req.query,
    });
    res.status(result.statusCode).set(result.headers).send(result.body);
  });
};
