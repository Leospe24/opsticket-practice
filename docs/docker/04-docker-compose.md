# Multi-Container Orchestration Reference (`docker-compose.yml`)

This document explains the architecture, networking, security hardening, and validation tools used for [`docker-compose.yml`](file:///home/leo/leo/daily-practice-lab/opsticket-practice/ops-ticket-devops-lab/docker-compose.yml).

---

## 1. Production-Grade `docker-compose.yml` Reference

```yaml
name: opsticket

services:
  backend:
    build:
      context: ./backend
    depends_on:
      database:
        condition: service_healthy
    environment:
      DB_HOST: database
      DB_NAME: ${DB_NAME:-opsticket}
      DB_PASSWORD: ${DB_PASSWORD}
      DB_PORT: 5432
      DB_USER: ${DB_USER:-postgres}
      FRONTEND_URL: ${FRONTEND_URL:-http://localhost}
      JWT_SECRET: ${JWT_SECRET}
      PORT: ${PORT:-3000}
    networks:
      - backend-net
      - frontend-net
    restart: unless-stopped
    healthcheck:
      test: [ "CMD-SHELL", "wget --no-verbose --tries=1 --spider http://127.0.0.1:${PORT:-3000}/health || exit 1" ]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 10s
    security_opt:
      - no-new-privileges:true

  database:
    image: postgres:16-alpine
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      POSTGRES_DB: ${DB_NAME:-opsticket}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
      POSTGRES_USER: ${DB_USER:-postgres}
    networks:
      - backend-net
    restart: unless-stopped
    healthcheck:
      test: [ "CMD-SHELL", "pg_isready -U ${DB_USER:-postgres} -d ${DB_NAME:-opsticket}" ]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 10s
    security_opt:
      - no-new-privileges:true

  frontend:
    build:
      context: ./frontend
    depends_on:
      backend:
        condition: service_healthy
    ports:
      - '127.0.0.1:${FRONTEND_PORT:-80}:8080'
    networks:
      - frontend-net
    restart: unless-stopped
    security_opt:
      - no-new-privileges:true

networks:
  backend-net:
    driver: bridge
  frontend-net:
    driver: bridge

volumes:
  postgres_data:
```

---

## 1.5 Whole-File Summary: The "Core 4" Building Blocks of `docker-compose.yml`

Think of `docker-compose.yml` as the blueprint for a small office building. While the specific containers inside `services:` change from project to project, the **Core 4 Top-Level Sections** follow a universal pattern:

1. **`name: opsticket` — The Building's Nameplate (Universal):**
   * Gives the entire stack a fixed prefix (`opsticket`) for images (`opsticket-backend`), containers, networks (`opsticket_backend-net`), and volumes (`opsticket_postgres_data`).
   * **Why we have it:** Without `name:`, Docker guesses the prefix from your folder name—if someone renames the folder, Docker loses track of your existing containers and database volume! *(Also replaces the deprecated `version: '3.8'` line).*
2. **`services:` — The Workers / Containers (Project-Specific):**
   * Each item under `services:` is one running container (`database`, `backend`, `frontend`).
   * **Why we have it:** Defines *what* containers the project needs and how each one runs (`build:` vs `image:`, `environment:`, `ports:`, `depends_on:`, `healthcheck:`).
3. **`networks:` — The Private Internal Wi-Fi / Cables (Universal for Multi-Container Apps):**
   * Without a custom `networks:` block, Docker puts all containers in one shared room (`default`) where any container can talk to any other container.
   * **Why we have it:** Splitting into `frontend-net` and `backend-net` lets `frontend` talk to `backend` and `backend` talk to `database`, while completely blocking `frontend` from ever reaching `database` directly.
4. **`volumes:` — The External Hard Drive (Used Whenever You Need Persistent Data):**
   * By default, containers have amnesia—running `docker compose down` wipes everything saved inside a container's disk.
   * **Why we have it:** Declaring `postgres_data:` creates a permanent storage folder on the host machine so database records (users and tickets) survive container restarts, deletions, and upgrades.

### 🎤 The 30-Second Interview Answer ("Walk me through your `docker-compose.yml`")
> *"My `docker-compose.yml` is structured around the 4 core top-level sections: `name`, `services`, `networks`, and `volumes`. `name` locks the project prefix, `services` defines our 3 project tiers (`frontend`, `backend`, `database`) with healthchecks and startup ordering (`service_healthy`), `networks` isolates traffic into `frontend-net` and `backend-net` so the frontend can never talk directly to the database, and `volumes` provides persistent storage (`postgres_data`) so PostgreSQL data survives container restarts."*

---

## 1.6 The "Mini-AWS on Your Laptop" Mental Map (`docker-compose.yml` $\leftrightarrow$ AWS Cloud)

In a cloud-native project, `docker-compose.yml` is your **free local simulator** on your laptop. Once you deploy to AWS with Terraform, every piece of `docker-compose.yml` maps 1-to-1 to a real AWS cloud service—while your **`Dockerfile`s** stay the exact same in both places!

| The Problem You Are Solving | 💻 On Your Laptop (`docker-compose.yml`) | ☁️ In the Cloud (`terraform/` + AWS) |
| :--- | :--- | :--- |
| **Isolating Public vs. Private Traffic** | `networks:` (`frontend-net` vs. `backend-net`) | **AWS VPC** (Public Subnets vs. Private Subnets + **Security Groups**) |
| **Keeping Database Data Safe & Backed Up** | `database:` service + `volumes: postgres_data` | **Amazon RDS** (Managed PostgreSQL with persistent storage & automated backups) |
| **Self-Healing If the App Crashes at 3 AM** | `restart: unless-stopped` + `healthcheck:` | **AWS ECS Service / Auto Scaling + ALB Health Checks** (replaces unhealthy tasks automatically) |
| **Single Front Door for Users** | `frontend:` exposing port `80` (Nginx `/api/` proxy) | **Application Load Balancer (ALB)** on port `80`/`443` |
| **Injecting Passwords Safely** | `.env` file (`${DB_PASSWORD}`) | **AWS Secrets Manager / SSM Parameter Store** |
| **The Actual App Code Inside the Box** | Built from **`backend/Dockerfile`** & **`frontend/Dockerfile`** | **Exact same `Dockerfile`s!** (Built in GitHub Actions & pushed to **AWS ECR**) |

---

## 1.7 Individual Service-by-Service Breakdown (And What Breaks at 3 AM If Removed)

### Tier 1: `database` Service (PostgreSQL 16)
* **`image: postgres:16-alpine`:** Uses the official pre-built PostgreSQL image from Docker Hub (no custom `Dockerfile` needed).
* **Why NO `ports:` block on `database`:** `ports:` only opens a door to the outside host machine. Because `backend` talks to `database:5432` privately over `backend-net`, leaving `ports:` off hides the database completely from the outside world. *(Only add `ports: - "127.0.0.1:5432:5432"` temporarily if connecting a desktop GUI tool like pgAdmin/DBeaver).*
* **`volumes: - postgres_data:/var/lib/postgresql/data` ("Upgrading Without Wiping Data"):** Separates the disposable container from customer data so recreating or upgrading the container never deletes your users and tickets.
* **`networks: - backend-net` ("Containing a Break-In"):** Plugs the database *only* into `backend-net`, building a brick wall between `frontend` and `database`.
* **`restart: unless-stopped` ("The 3:00 AM Sleep Saver"):** Docker defaults to `restart: "no"`. Setting `unless-stopped` gives automatic self-healing if the database crashes or the host reboots overnight.
* **`healthcheck:` (`pg_isready`) ("Turned On vs. Actually Ready"):** PostgreSQL takes ~4 seconds after starting before it can accept SQL queries. This healthcheck acts as a red traffic light that keeps `backend` waiting until Postgres is 100% ready for connections.
* **`security_opt: - no-new-privileges:true` ("Blocking Admin Takeover"):** Prevents any process inside the container from using `sudo` or `setuid` to escalate to `root`.

### Tier 2: `backend` Service (Node.js / Express API)
* **`build: context: ./backend`:** Tells Docker Compose to build the image locally using `./backend/Dockerfile`.
* **`depends_on: database: condition: service_healthy`:** Waits for `database`'s `pg_isready` healthcheck to turn green (`healthy`) before starting `backend`—preventing `npm run migrate` from crashing with `Connection Refused`.
* **`environment:` (`DB_HOST: database`, etc.):** Passes runtime config and secrets from `.env`. Setting `DB_HOST: database` uses Docker's built-in internal DNS to resolve the `database` service name to its container IP automatically!
* **`networks: [backend-net, frontend-net]` ("The Bridge Between Both Worlds"):** `backend` is the **only** container plugged into **both** networks so it can receive `/api/` requests from `frontend` (`frontend-net`) and query `database` (`backend-net`).
* **Why NO `ports:` block on `backend`:** Because `frontend` (Nginx) forwards `/api/*` requests to `http://backend:3000` over `frontend-net`, `backend` does not need port `3000` exposed to the outside world.
* **`healthcheck:` (`wget --spider http://127.0.0.1:3000/health`):** Verifies every 10s that Express is running *and* connected to PostgreSQL (`SELECT 1`) before allowing `frontend` to start. *(Uses `127.0.0.1` instead of `localhost` so Alpine `wget` uses IPv4 instead of IPv6 `[::1]`).*

### Tier 3: `frontend` Service (React SPA + Unprivileged Nginx)
* **`build: context: ./frontend`:** Builds the multi-stage image using `./frontend/Dockerfile`.
* **`depends_on: backend: condition: service_healthy`:** Waits until `backend` has finished running database migrations and `/health` returns `200 OK` before opening the website.
* **`ports: - '127.0.0.1:${FRONTEND_PORT:-80}:8080'` ("The Single Front Door"):**
  * Maps port `80` on your laptop to unprivileged port `8080` inside the Nginx container.
  * Prefixing with `127.0.0.1:` ensures only your own laptop browser can access it (preventing exposure on public Wi-Fi).
* **`networks: - frontend-net`:** Plugs `frontend` *only* into `frontend-net` so it can talk to `backend`, but can never see or reach `database`.

---

## 2. Key Architectural Decisions Explained

### A. `name: opsticket` Instead of Deprecated `version: '3.8'`
* In modern Docker Compose V2 (Compose Specification), the `version:` key is officially deprecated.
* Adding `name: opsticket` at line 1 locks the project namespace so images (`opsticket-backend`, `opsticket-frontend`), networks (`opsticket_backend-net`), and volumes (`opsticket_postgres_data`) are named consistently even if a developer renames the git repository folder.

### B. Two-Tier Network Isolation (`frontend-net` vs. `backend-net`)
```mermaid
flowchart LR
    FE["frontend (Nginx :8080)"] -- "frontend-net" --> BE["backend (Express :3000)"]
    BE -- "backend-net" --> DB[("database (PostgreSQL :5432)")]
```
* **Without custom networks:** Docker places all 3 containers on a single shared bridge network (`default`), allowing the `frontend` container to reach `database:5432` directly.
* **With `frontend-net` and `backend-net`:**
  * `frontend` only belongs to `frontend-net`.
  * `database` only belongs to `backend-net`.
  * `backend` bridges both networks.
  * **Result:** `frontend` cannot ping or connect to `database`—mirroring public vs. private subnets in AWS VPC!

### C. Single Entry Point (API Gateway) & Loopback Interface Binding (`127.0.0.1:`)
* **Why `database` and `backend` do NOT expose `ports:`:**
  Because [`frontend/nginx.conf`](file:///home/leo/leo/daily-practice-lab/opsticket-practice/ops-ticket-devops-lab/frontend/nginx.conf) proxies `/api/` requests internally to `http://backend:3000`, `frontend` acts as the **Single Entry Point (Reverse Proxy / API Gateway)** on port `80`. Neither `backend` (`3000`) nor `database` (`5432`) needs a host port mapped unless you are connecting a desktop tool like DBeaver/pgAdmin.
* **Why `127.0.0.1:` is used on exposed ports:**
  Writing `"80:8080"` binds the port to `0.0.0.0` (all network interfaces) and modifies Linux `iptables` directly—bypassing `ufw` and exposing local containers to anyone on the same Wi-Fi/LAN. Prefixing port mappings with `127.0.0.1:` ensures only your local machine can reach the port (`dclint` rule `no-unbound-port-interfaces`).

### D. Variable Fallbacks (`${VAR:-default}`) vs. Required Secrets (`${VAR:?error}`)
* **`${VAR:-default}` (Local Dev & Interview Demos):**
  Provides a fallback default so any developer or interviewer can clone the repo and run `docker compose up` immediately without creating a `.env` file.
* **`${VAR:?error}` (Production Compose Secret Enforcement):**
  > [!WARNING]
  > Writing plain `${DB_PASSWORD}` (without `:?`) does **NOT** stop Docker Compose if the variable is missing—it silently passes an empty string `""`!
  > To force Docker Compose to abort startup when a production secret is missing, use `${DB_PASSWORD:?DB_PASSWORD must be set in .env}` and `${JWT_SECRET:?JWT_SECRET must be set in .env}`.

### E. Scaling Replicas (`container_name:`) & How Kubernetes Handles Image Versioning (`image:` Tags)

There are two critical naming and versioning concepts in Docker, Docker Compose, and Kubernetes that often get confused:

#### 1. Why Hardcoding `container_name:` Breaks Scaling Replicas
* **`image:` is the Blueprint; `container_name:` is the Running Instance:**
  100 running containers can all run from the exact same `image:`. However, Docker requires every running container on a host to have a **unique `container_name`**.
* **What breaks if you add `container_name: opsticket-backend`:**
  If you try to scale the backend to 3 replicas (`docker compose up --scale backend=3`), the 2nd replica immediately fails with:
  ```text
  Error response from daemon: Conflict. The container name "/opsticket-backend" is already in use
  ```
* **The Fix:** Never hardcode `container_name:` on scalable services. When omitted, Docker Compose automatically appends the replica number (`opsticket-backend-1`, `opsticket-backend-2`, `opsticket-backend-3`), just like Kubernetes appends a unique Pod hash (`opsticket-backend-7d9c8b-x9z2p`).

#### 2. Why Hardcoding `:latest` on `image:` Breaks Kubernetes & Rollbacks
In production orchestrators (Kubernetes, AWS ECS, or production Compose deployments), using a static/mutable tag like `image: opsticket-backend:latest` causes two major production failures:
1. **The Kubernetes Node Cache Trap (`imagePullPolicy: IfNotPresent`):**
   If a Kubernetes worker node already has `opsticket-backend:latest` cached on disk, and you push a bugfix that overwrites `:latest` in ECR/Docker Hub, Kubernetes looks at the deployment YAML, sees the tag string hasn't changed (`:latest == :latest`), and **does not pull your new code**—leaving new Pods running the old cached image!
2. **Impossible Rollbacks at 2 AM:**
   When every CI/CD build overwrites `:latest` in the container registry, the previous working image loses its tag. If a new deployment crashes in production, you cannot easily roll back to the previous version because `:latest` was overwritten.

#### 3. How Production CI/CD & Kubernetes Handle Image Versioning
* **Local Dev (`docker-compose.yml`):**
  Uses `build:` (with `name: opsticket` at line 1) to build directly from local source code. (`dclint` enforces rule `no-build-and-image` so local `build:` and remote `image:` are not mixed in the same dev file.)
* **Production / CI-CD / Kubernetes:**
  Never builds from source on the server. Instead, CI/CD builds the image once, tags it with an **immutable version**—either the **Git Commit SHA** (`opsticket-backend:a1b2c3d`) or **Semantic Version** (`opsticket-backend:v1.2.0`)—pushes it to ECR/Docker Hub, and injects it via an environment variable:
  ```yaml
  # In a production deployment or Kubernetes manifest:
  image: 123456789012.dkr.ecr.us-east-1.amazonaws.com/opsticket-backend:${IMAGE_TAG}
  ```
  Because every commit has a unique `${IMAGE_TAG}` (e.g., `a1b2c3d` → `f4e5d6c`), Kubernetes immediately detects the tag change, pulls the exact new image on every node, and can roll back to `a1b2c3d` in seconds if anything goes wrong!

---

## 3. How to Validate & Lint `docker-compose.yml`

### 1. Built-in Syntax & Variable Validator (`docker compose config`)
```bash
# Quiet validation (exits 0 if valid)
docker compose config -q && echo "✅ Valid Docker Compose syntax!"

# Print rendered YAML with all ${VAR:-default} values interpolated
docker compose config
```

### 2. Docker Compose Linter (`dclint`)
```bash
# Check for errors, unbound ports, and canonical key ordering
docker run --rm -t -v "$(pwd):/app" zavoloklom/dclint /app/docker-compose.yml

# Auto-fix formatting and key ordering warnings
docker run --rm -v "$(pwd):/app" zavoloklom/dclint --fix /app/docker-compose.yml
```

### 3. Trivy IaC Config Scanner (`trivy config`)
> [!NOTE]
> `trivy config` scans `Dockerfile`, Terraform (`.tf`), and Kubernetes manifests—not `docker-compose.yml`. Always point `trivy config` at the repository folder (`/workspace`) so it discovers all `Dockerfile`s automatically:
```bash
docker run --rm -v "$(pwd):/workspace" aquasec/trivy config /workspace
```
