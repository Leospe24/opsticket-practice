const express = require("express");
const helmet = require("helmet");
const cors = require("cors");
const rateLimit = require("express-rate-limit");
const client = require("@prometheus-io/client");

const db = require("./db");
const authRoutes = require("./routes/auth");
const ticketRoutes = require("./routes/tickets");

const app = express();

const FRONTEND_URL = process.env.FRONTEND_URL;
if (!FRONTEND_URL) {
  throw new Error("FRONTEND_URL environment variable is required");
}

app.use(helmet());
app.use(cors({ origin: FRONTEND_URL }));
app.use(express.json());

// Prometheus Metrics Regitry (RED Method: Rate, Errors, Duration)
const register = new client.Registry();

// Collect Node.js CPU, RAM, and event loop metrics (skip in Jest tests so timers don't keep Jest open)
if (process.env.NODE_ENV !== "test") {
  client.collectDefaultMetrics({ register });
}

const httpRequestTotal = new client.Counter({
  name: "http_requests_total",
  help: "Total number of HTTP requests handled by Opsticket API",
  labelNames: ["method", "route", "status_code"],
  registers: [register],
});

const httpRequestDuration = new client.Histogram({
  name: "http_request_duration_seconds",
  help: "HTTP request duration in seconds",
  labelNames: ["method", "route", "status_code"],
  buckets: [0.01, 0.05, 0.1, 0.3, 0.5, 1, 2], // Buckets for response time in seconds
  registers: [register],
});

// Middleware: record count, status code, and latency when each response finishes
app.use((req, res, next) => {
  if (req.path === "/metrics") return next();
  const end = httpRequestDuration.startTimer();
  res.on("finish", () => {
    const route = req.route ? `${req.baseUrl}${req.route.path}` : req.path;
    const labels = {
      method: req.method,
      route,
      status_code: String(res.statusCode),
    };
    httpRequestTotal.inc(labels);
    end(labels);
  });
  next();
});

// Prometheus metrics scrape endpoint (internal on port 3000)
app.get("/metrics", async (_req, res) => {
  res.setHeader("Content-Type", register.contentType);
  res.send(await register.metrics());
});

const authRateLimit = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 5, // 5 requests per window
  message: { error: "Too many requests, please try again later." },
  standardHeaders: true,
  legacyHeaders: false,
});

// Skip rate limiting in test environment to allow test suites to run
if (process.env.NODE_ENV !== "test") {
  app.use("/api/auth", authRateLimit);
}
app.use("/api/auth", authRoutes);
app.use("/api/tickets", ticketRoutes);

// Internal ALB health check (hits container directly on port 3000)
app.get("/health", async (_req, res) => {
  try {
    await db.raw("SELECT 1");
    res.json({ status: "UP", database: "CONNECTED" });
  } catch (err) {
    res.status(503).json({ status: "DOWN", reason: "Database unreachable" });
  }
});

// Public health check — accessible via ALB at /api/health
app.get("/api/health", async (_req, res) => {
  try {
    await db.raw("SELECT 1");
    res.json({ status: "UP", database: "CONNECTED" });
  } catch (err) {
    res.status(503).json({ status: "DOWN", reason: "Database unreachable" });
  }
});

// 404 fallback
app.use((_req, res) => {
  res.status(404).json({ error: "Not found" });
});

// Global error handler
app.use((err, _req, res, _next) => {
  console.error("Unhandled error:", err);
  res.status(err.status || 500).json({
    error: err.message || "Internal server error",
  });
});

module.exports = app;
