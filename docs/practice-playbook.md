# 🎯 DevOps Hands-On Practice Playbook (Project-Based System)

This playbook defines our repeatable **60-minute project-based session structure**, how **Linux, Bash, Python (`boto3`), CLI, and Troubleshooting** weave into every stack layer, and our **3-month project arc**.

---

## 1. The Golden Rule for Missed Days (Zero-Guilt Rotation)

**Treat Day 1–5 as a 5-Session Rotation — NOT rigid calendar weekdays (Monday–Friday).**

* If power, internet, or personal life keeps you away for a day (or a week), **you are never "behind" and you never have to skip a topic**.
* Simply pick up on the **next session in the rotation** whenever you return.
* **Smart Offline / Online Swap:**
  * **Weak / No Internet?** Pick a **Local Session** (**Day 1: Docker + Bash** or **Day 5: Linux + Local Monitoring**).
  * **Good Internet?** Pick a **Cloud / GitHub Session** (**Day 2: CI**, **Day 3: Terraform + AWS**, or **Day 4: CD**).

---

## 2. The Repeatable 60-Minute Session Formula

Every 1-hour focused session follows the same 4-stage loop:

| Time | Stage | Goal |
| :--- | :--- | :--- |
| **0–10 min** | **CLI Warm-Up & Live Check** | Run the core terminal commands for today's tool (`docker compose ps`, `git status`, `terraform plan`, `aws sts get-caller-identity`, etc.) to build CLI muscle memory. |
| **10–35 min** | **Hands-On Upgrade (+ Linux / Bash / Python)** | Build **one concrete improvement** on the live project—weaving in Linux, Bash, or Python wherever it naturally solves a real problem. |
| **35–50 min** | **Break & Fix Troubleshooting Drill** | Break 1 realistic piece of today's layer, diagnose it strictly from logs and CLI output (like an on-call engineer), and fix it. |
| **50–60 min** | **Document, Git & 2-Question Interview Check** | Log any real catches in `docs/.../troubleshooting.md`, commit/PR cleanly when ready, and answer 2 short interview questions out loud in plain English. |

* **Evening Session (1–2 Hours — Flexible):**
  1. **10-Min "1 Doc + Quiz Me" Recall:** Skim **one** existing file in `docs/` (especially its Plain-English Summary, 30-Second Interview Answer, and `troubleshooting.md`), then close it and ask for a 3-question mock interview quiz on it.
  2. **Review & Deep Dive:** Revisit anything that felt fuzzy in the morning, ask Q&A, or run an extra Break & Fix scenario.

---

## 3. The 5-Session Rotation (With Linux, Bash & Python Baked Into Every Stage)

### Session 1 — Docker & Containers (+ Linux & Bash)
* **CLI Warm-Up:** `docker compose ps`, `docker logs`, `docker exec`, `docker network ls`, `docker volume ls`.
* **Upgrades / Automation:** Dual-network isolation proof (`frontend-net` vs. `backend-net`), persistent volume verification, Bash PostgreSQL backup/restore script (`scripts/backup-db.sh` with `pg_dump` + `gzip`), free Docker Hub push test.
* **Troubleshooting:** Unhealthy containers, broken env vars, DNS/network isolation errors, port conflicts.

### Session 2 — CI & DevSecOps (+ CLI & Bash)
* **CLI Warm-Up:** Local `hadolint`, `trivy image`, `trivy config`, `dclint`, `npm test`.
* **Upgrades / Automation:** Harden `.github/workflows/ci.yml`, apply CI workflow + branch protection to the Fullstack Portfolio project.
* **Troubleshooting:** Failing unit tests, Trivy CVE triage (patch vs. `.trivyignore`), Hadolint rule catches, YAML/working-directory bugs.

### Session 3 — Terraform & AWS Cloud (+ Python `boto3`)
* **CLI Warm-Up:** `aws sts get-caller-identity`, `terraform fmt -check`, `terraform validate`, `terraform plan`.
* **Upgrades / Automation:**
  * Refactor `terraform/` with `variables.tf`, `outputs.tf`, **reusable Terraform Modules**, and **Dev / Staging / Prod environments** (`.tfvars` / workspaces).
  * Write Python **`scripts/aws_audit.py`** (`boto3`) to detect any leftover billable AWS resources.
  * **Cloud Architecture Labs (on `builder-lab` $100 credit):** **Docker $\rightarrow$ Amazon RDS Migration Lab**, **Terraform Drift Detection & Remediation Break-Fix** (change a resource manually in AWS Console $\rightarrow$ catch & fix via `terraform plan/apply`), and **Blue/Green Deployment** architecture concepts.
* **Month 2 Architectural Contrast (Fullstack Portfolio Repo):** Static frontend on **S3 + CloudFront + Route 53 / Cloudflare**, API backend + **Redis caching** — giving two completely different real-world AWS architectures to compare in interviews!
* **Troubleshooting:** State locks, drift detection, IAM/Security Group blocks, ECR empty-repo ordering.

### Session 4 — CD & Cloud Deployments (+ Python)
* **CLI Warm-Up:** GitHub Actions run inspection, OIDC role & ECR repo checks.
* **Upgrades / Automation:** Write Python **`scripts/smoke_test.py`** (polls `/api/health` with retry loop + JSON validation) and wire it into `.github/workflows/deploy.yml` right after `terraform apply`.
* **Troubleshooting:** OIDC trust policy failures, failed post-deploy health checks, EC2 `user_data` boot debugging.

### Session 5 — Observability & Server Ops (+ Linux & Python)
* **CLI Warm-Up:** Core Linux diagnostics (`ss -tulpn`, `df -h`, `free -h`, `curl -w`, `docker stats`).
* **Upgrades / Automation:**
  * **App Instrumentation (`prom-client`):** What metrics to expose (RED method: **Rate, Errors, Duration** + CPU/RAM) via `/metrics` in `backend/src/app.js`.
  * **Containerized Monitoring Stack:** Run **Prometheus + Grafana** as containers via `docker-compose.monitoring.yml` override + **Slack Alerting** webhook integration.
  * **Cloud Monitoring (AWS):** **CloudWatch Alarms + SNS email notifications** in Terraform (`terraform/monitoring.tf`).
  * **Synthetic Load:** Python **`scripts/traffic_generator.py`** to light up live Grafana graphs and test alerting thresholds.
* **Troubleshooting:** Simulate high traffic / `429` rate limits / DB downtime (`docker compose stop database`) and trace root causes through metrics, alerts, and logs (continuous observability loop).

---

## 4. The 3-Month Project Arc

1. **Month 1 — Harden `OpsTicket` (v2):**
   Complete the Session 1–5 upgrades above (Docker Compose lab, Bash DB backup, Python `smoke_test.py` & `boto3` `aws_audit.py`, Terraform variables/modules, monitoring).
2. **Month 2 — Prove Independence on a 2nd Real Stack (Fullstack Portfolio):**
   Apply Docker, CI/CD, Terraform, and Monitoring to your own `client`/`server`/`MongoDB` portfolio project with minimal hints.
3. **Month 3 — Gradual Kubernetes + Portfolio Capstone Polish + Mock Interviews:**
   * Keep **Ansible** on hold; introduce **Kubernetes** gradually on `OpsTicket` locally (`kind`/`minikube` — `$0.00`: Pods, Deployments, Services, ConfigMaps, Secrets, `kubectl` troubleshooting).
   * Build a master root `README.md` with architecture diagrams & live CI/CD badges + run realistic Junior DevOps mock interviews.

---

## 5. Current Progress Tracker

- [x] **Core v1 Build:** Dockerfiles, `docker-compose.yml`, `ci.yml`, `terraform/` (VPC/SG/IAM/ECR/EC2), `terraform-bootstrap/` (S3 + OIDC), `deploy.yml`
- [x] **Isolated `Dockerfile` Lab & Break-Fix:** Completed (`01-dockerfile-isolated-lab.md`, `troubleshooting.md`, all 7 experiments in `docker-break-fix.md`, `127.0.0.1` IPv4 healthcheck fix)
- [x] **Session 1 Completed:** `docker compose` live 3-tier verification, dual-network isolation proof (`nc -zv`), Bash `backup-db.sh` & `restore-db.sh` live DR drill, and `502 Bad Gateway` / Postgres volume password Break & Fix drill
- [x] **Commit Session 1 PR:** Push `feature/docker-hardening-and-dr-scripts` PR to `main` and verify CI passes ✅
- [x] **Session 2 Completed:** Upgraded `ci.yml` with `concurrency:`, `docker compose config -q`, and Job #5 (`security`: Gitleaks + ShellCheck); verified live Gitleaks (`aws-access-token`) & ShellCheck (`SC2034`/`SC2086`/`SC2153`) detection drills
- [x] **Session 3 (Part 1) Completed:** Retired old `977308214565` bootstrap (purged versioned S3 via `aws s3api`), upgraded `terraform-bootstrap/` & `terraform/` to 100% portable multi-account/region IaC (`default_tags`, `data.aws_region`, `data.aws_availability_zones`, `outputs.tf`) on `builder-lab` (`676320381319` / `eu-north-1`), and built Python `boto3` `scripts/aws_audit.py`
- [x] **Session 4 Completed:** Built zero-dependency Python `scripts/smoke_test.py` (retry loop, latency timer, JSON `/api/health` verifier) and wired dynamic `vars.AWS_REGION`, post-apply `smoke_test.py`, and post-destroy `aws_audit.py` into `.github/workflows/deploy.yml`
- [x] **Session 5 Completed:** Instrumented `backend/src/app.js` with `@prometheus-io/client` RED `/metrics`, built containerized Prometheus + Grafana (`docker-compose.monitoring.yml`), ran live DB outage drill with Python `scripts/traffic_generator.py`, and provisioned AWS CloudWatch Alarms + SNS (`terraform/monitoring.tf`)
- [ ] **Next Ticket — Session 3 (Part 2):** Terraform Modules, Dev/Staging/Prod `.tfvars`, Drift Detection Break & Fix, and **Docker $\rightarrow$ Amazon RDS Migration Lab** on `builder-lab`
- [ ] **Next Ticket — Session 5:** Prometheus + Grafana + Python `traffic_generator.py`
- [ ] **Month 2:** Fullstack Portfolio (`client`/`server`/`MongoDB`) DevOps Pipeline
- [ ] **Month 3:** Local Kubernetes on `OpsTicket` + Master `README.md` + Mock Interviews
