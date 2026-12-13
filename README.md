# OpsTicket — DevOps & DevSecOps Practice Lab

[![CI Pipeline](https://github.com/Leospe24/opsticket-practice/actions/workflows/ci.yml/badge.svg)](https://github.com/Leospe24/opsticket-practice/actions/workflows/ci.yml)
[![CD Deploy Pipeline](https://github.com/Leospe24/opsticket-practice/actions/workflows/deploy.yml/badge.svg)](https://github.com/Leospe24/opsticket-practice/actions/workflows/deploy.yml)

A hands-on **DevOps, DevSecOps, and Cloud Automation practice lab** built around the 3-tier **OpsTicket** application (React/Vite + Nginx, Node.js/Express, PostgreSQL 16).

Rather than focusing only on building an app once, this repository focuses on **Day-2 operational discipline**: container hardening, layered CI security gates, portable multi-account Terraform IaC, automated deployment verification, Bash/Python operational tooling, and real break-and-fix troubleshooting logs.

---

## What's Implemented

| Area | Highlights |
| :--- | :--- |
| **Containers & Local Ops** | Multi-stage non-root Dockerfiles (`tini` PID 1 init, BuildKit npm cache, IPv4 `127.0.0.1` healthchecks), dual-network `docker-compose.yml` (`frontend-net` / `backend-net` isolation, `service_healthy` startup), and tested Bash PostgreSQL backup/restore scripts ([`scripts/backup-db.sh`](scripts/backup-db.sh), [`scripts/restore-db.sh`](scripts/restore-db.sh)). |
| **DevSecOps CI (`ci.yml`)** | 5 parallel jobs with `concurrency` cancellation: Frontend & Backend unit tests (with Postgres 16 service), Hadolint, `docker compose config -q`, Trivy (Docker image CVEs & Terraform IaC), Gitleaks (`fetch-depth: 0` full-history secret scan), and ShellCheck. |
| **Portable AWS IaC (`terraform/`)** | Multi-account/region Terraform using explicit 4-block S3 remote state (`use_lockfile = true`), GitHub OIDC (`terraform-bootstrap/`), dynamic `data` region & AZ lookups, `default_tags`, VPC, Security Groups, IAM Instance Profile, ECR, and EC2 host. |
| **Automated CD & Verification (`deploy.yml`)** | Passwordless AWS OIDC (`terraform plan` on push to `main`; manual `plan` / `apply` / `destroy`), dynamic `AWS_REGION` repository variable, zero-dependency Python post-deploy smoke test ([`scripts/smoke_test.py`](scripts/smoke_test.py)), clickable `$GITHUB_STEP_SUMMARY` live URL, and post-destroy Python `boto3` cost audit ([`scripts/aws_audit.py`](scripts/aws_audit.py)). |
| **Observability & Alerting** | Express RED `/metrics` (`@prometheus-io/client`), containerized Prometheus + Grafana override ([`docker-compose.monitoring.yml`](docker-compose.monitoring.yml)), Python synthetic traffic generator ([`scripts/traffic_generator.py`](scripts/traffic_generator.py)), and AWS CloudWatch Alarms + SNS ([`terraform/monitoring.tf`](terraform/monitoring.tf)). |
| **Next Up (In Progress)** | Grafana Provisioning as Code + Slack alerts, Terraform Modules, Drift Detection drills, and Amazon RDS migration lab. |

---

## Quick Local Start

```bash
# 1. Start the 3-tier stack (database -> backend -> frontend in strict health order)
docker compose up -d --build

# 2. Verify end-to-end health (Nginx -> Express -> PostgreSQL)
python3 scripts/smoke_test.py http://127.0.0.1 5 2

# 3. Stop containers cleanly (preserves postgres_data volume)
docker compose down
```

---

## Engineering Guides & Troubleshooting Logs (`docs/`)

Every stage is documented alongside real errors encountered and resolved chronologically:

* **Docker & Break-Fix Labs:**
  * [Backend Dockerfile Guide](docs/docker/01-backend-dockerfile.md) | [Frontend Multi-Stage Guide](docs/docker/03-frontend-dockerfile.md) | [Docker Compose Reference](docs/docker/04-docker-compose.md)
  * [Technical Concepts Deep-Dive](docs/docker/06-technical-concepts-deep-dive.md)
  * [Break-Fix Labs & Troubleshooting](docs/docker/break-fix/troubleshooting.md) | [Full Docker Troubleshooting Log](docs/docker/troubleshooting.md)
* **GitHub Actions CI/CD:**
  * [CI Pipeline Architecture](docs/github/01-ci-pipeline.md) | [CD Pipeline & AWS OIDC Guide](docs/github/02-cd-and-roadmap.md)
  * [CI/CD Troubleshooting Log](docs/github/troubleshooting.md)
* **Terraform & AWS Cloud:**
  * [Bootstrap, Remote State, ECR & IAM](docs/terraform/01-bootstrap-and-ecr.md) | [Custom VPC, Security & EC2](docs/terraform/02-vpc-security-and-ec2.md)
  * [Portable Multi-Account IaC & `boto3` Audit](docs/terraform/03-portable-iac-and-boto3-audit.md)
  * [Terraform & AWS Troubleshooting Log](docs/terraform/troubleshooting.md)
* **Observability & Monitoring:**
  * [RED Metrics, Prometheus/Grafana & CloudWatch Alerting](docs/monitoring/01-observability-and-alerting.md)
