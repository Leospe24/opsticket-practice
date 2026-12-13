# 01 — Observability, RED Metrics, Prometheus/Grafana & CloudWatch Alerting

This guide explains how we instrumented `OpsTicket` with production SRE metrics (**`@prometheus-io/client`**), deployed a containerized **Prometheus + Grafana** monitoring stack using a Docker Compose override file, tested a live database outage with **`scripts/traffic_generator.py`**, and provisioned **AWS CloudWatch Alarms + SNS** in Terraform.

---

## 1. The 3 Metric Layers Real Organizations Track

1. **Infrastructure Metrics — USE Method (Utilization, Saturation, Errors):**
   * *Question:* "Is the server/container running out of CPU, RAM, or disk?"
   * *Source:* `collectDefaultMetrics()` in Node.js (CPU, heap RAM, event-loop lag) and **AWS CloudWatch** (`CPUUtilization`, `StatusCheckFailed`) on EC2.
2. **Application Metrics — RED Method (Rate, Errors, Duration):**
   * *Question:* "What is the user actually experiencing on the API right now?"
   * **Rate (`http_requests_total` — Counter):** Requests/sec by `method`, `route`, `status_code`.
   * **Errors (`status_code="5xx"` / `4xx`):** Percentage of failed requests (`500`/`502`/`503` outages, or `401`/`429` auth spikes).
   * **Duration (`http_request_duration_seconds` — Histogram):** Latency buckets (`10ms`–`2s`) used to compute **p95 / p99 latency** (not averages, which hide slow outliers!).
3. **Business Metrics (Product-Defined):**
   * *Question:* "Is the actual business functioning?" (e.g., `tickets_created_total`, `orders_completed_total`).

### How RED Metrics Power SLIs & SLOs
* **Availability SLI $\rightarrow$ SLO:**
  ```promql
  100 * sum(rate(http_requests_total{status_code=~"5.."}[1m])) / sum(rate(http_requests_total[1m]))
  ```
  *(Target SLO: $\ge 99.9\%$ non-5xx responses.)*
* **Latency SLI $\rightarrow$ SLO (p95 Duration):**
  ```promql
  histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[1m])))
  ```
  *(Target SLO: 95% of requests complete in $< 0.3\text{s}$.)*
* **Traffic & Error Rate by Status Code:**
  ```promql
  sum by (status_code) (rate(http_requests_total[1m]))
  ```

---

## 2. Backend Instrumentation (`backend/src/app.js` & `@prometheus-io/client`)

* **Modern Package:** Replaced deprecated `prom-client@15.1.3` with the official **`@prometheus-io/client`** package (same API, zero deprecation warnings).
* **Jest CI Safety Guard:** Wrapped `client.collectDefaultMetrics({ register })` inside `if (process.env.NODE_ENV !== "test")` so background metric timers never hang Jest unit tests in CI.
* **Security Isolation:** Exposed `GET /metrics` strictly on internal container port `3000` (`backend:3000/metrics`). Because Nginx only proxies `/api/*` publicly, `/metrics` stays private on `backend-net` for Prometheus to scrape every 5 seconds.

---

## 3. Containerized Prometheus + Grafana (`docker-compose.monitoring.yml`)

Rather than bloating `docker-compose.yml`, monitoring runs via a **Compose Override File** ([`docker-compose.monitoring.yml`](../../docker-compose.monitoring.yml)) + [`monitoring/prometheus.yml`](../../monitoring/prometheus.yml):

```bash
# Validate merged Compose config
docker compose -f docker-compose.yml -f docker-compose.monitoring.yml config -q

# Boot all 5 containers (database, backend, frontend, prometheus, grafana)
docker compose -f docker-compose.yml -f docker-compose.monitoring.yml up -d --build

# Shut down all 5 cleanly (preserves postgres_data and grafana_data volumes)
docker compose -f docker-compose.yml -f docker-compose.monitoring.yml down
```

* **Prometheus UI:** `http://localhost:9090` (`Status -> Targets` confirms `opsticket-backend` is **`UP`**).
* **Grafana UI:** `http://localhost:3001` (`admin` / `admin`). Connect Prometheus using internal container DNS **`http://prometheus:9090`** (NOT `localhost:9090`!).
* **Slack Alerting Integration:** Inside Grafana (`Alerting -> Contact points -> Slack`), connect a Slack Incoming Webhook URL to trigger chat alerts whenever RED SLO thresholds breach.

---

## 4. Synthetic Traffic & Live Database Outage Drill (`scripts/traffic_generator.py`)

```bash
# Terminal 1: Generate weighted mixed traffic (80% /api/health, 10% 401, 10% 404)
python3 scripts/traffic_generator.py

# Terminal 2: Simulate a live PostgreSQL outage for ~20s, then recover
docker compose stop database
docker compose start database
```

### Real-World SRE Observation (Connection Pool Timeout Behavior)
* When `database` stopped, `/api/tickets` (`401` in `1ms`) and `/api/does-not-exist` (`404` in `5ms`) kept responding normally because neither queried PostgreSQL.
* Meanwhile, `/api/health` timed out at the client's `3s` timeout (`CONNECTION ERROR (timed out)`) because Knex's default pool waits up to `60s` for a DB connection before throwing `503`—causing the `HTTP 200` rate to drop sharply to `0` on Prometheus/Grafana until `[105] GET /api/health -> HTTP 200 (85ms)` recovered the instant PostgreSQL restarted.
* **Takeaway:** Always monitor **all 3 RED signals (Rate + Errors + Duration)** together, and configure short database acquisition timeouts in production so hung DB queries fail fast.

---

## 5. AWS CloudWatch Alarms & SNS (`terraform/monitoring.tf` — `$0.00` Free Tier)

Added [`terraform/monitoring.tf`](../../terraform/monitoring.tf) provisioning:
1. **`aws_sns_topic.alerts` (`opsticket-alerts`):** Central AWS alert topic (ready to attach Email via `aws_sns_topic_subscription` or a Slack Lambda without modifying alarms).
2. **`aws_cloudwatch_metric_alarm.ec2_high_cpu`:** Alerts if EC2 `CPUUtilization > 80%` for 2 consecutive 60s periods.
3. **`aws_cloudwatch_metric_alarm.ec2_status_check`:** Alerts if EC2 `StatusCheckFailed > 0` (`Maximum` statistic) for 2 consecutive 60s periods.

### Key Catches Logged During Day 5
1. **`@prometheus-io/client` option key:** `client.collectDefaultMetrics({ register })` requires the key name `register` (not `registry`).
2. **CloudWatch Dimension Case Sensitivity:** AWS EC2 requires capital **`InstanceId`** inside `dimensions = { InstanceId = aws_instance.web.id }`—lowercase `instanceId` applies without error but stays permanently in `Insufficient data`!
3. **`GreaterThanThreshold` Spelling & `Maximum` Statistic:** `StatusCheckFailed` (`0` or `1`) should use `statistic = "Maximum"` so even a single failed status check triggers immediately.
