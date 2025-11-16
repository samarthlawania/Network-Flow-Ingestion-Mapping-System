const { Pool } = require("pg");
require("dotenv").config();

// Database configuration
const dbConfig = {
  host: process.env.DB_HOST || "localhost",
  port: process.env.DB_PORT || 5432,
  database:
    process.env.NODE_ENV === "test"
      ? process.env.TEST_DB_NAME || "networkflow_test"
      : process.env.DB_NAME || "networkflow",
  user: process.env.DB_USER || "postgres",
  password: process.env.DB_PASSWORD || "kesebtaye",
  max: 20,
  idleTimeoutMillis: 30000,
  connectionTimeoutMillis: 2000,
};

// Create connection pool
const pool = new Pool(dbConfig);

// Handle pool errors
pool.on("error", (err) => {
  console.error("Unexpected error on idle client", err);
  process.exit(-1);
});

// Test connection only in production
if (process.env.NODE_ENV !== "test") {
  pool.connect((err, client, release) => {
    if (err) {
      console.error("Error acquiring client", err.stack);
    } else {
      console.log("Database connected successfully");
      release();
    }
  });
}

module.exports = {
  query: (text, params) => pool.query(text, params),
  getClient: () => pool.connect(),
  pool,
};
