# 06 — Docker & Cloud Architecture Technical Concepts (Deep-Dive & Exploration Guide)

This document captures the core architectural concepts connecting **`Dockerfile`**, **`docker-compose.yml`**, **Docker Networking**, and **AWS Cloud Infrastructure (Terraform)** for review, hands-on exploration, and interview preparation.

---

## 1. The Big Picture: `Dockerfile` vs. `docker-compose.yml` vs. AWS Cloud

### A. Why `Dockerfile` and `docker-compose.yml` Are Teammates, Not Competitors
* **`Dockerfile` = The Recipe for 1 Box (Build Time):**
  * Turns raw source code (`Node.js` or `React`) into a portable Docker image (`docker build`).
  * A `Dockerfile` **cannot** configure runtime settings like `restart: unless-stopped`, `volumes:`, `networks:`, or `depends_on:`.
* **`docker-compose.yml` = The Conductor for Multiple Boxes (Run Time):**
  * Runs multiple images together on one machine and controls how they interact (`networks`, `volumes`, `restart`, `healthcheck`, `environment`).

### B. `build:` vs. `image:` in `docker-compose.yml`
1. **Local Development Mode (`build: ./backend`):**
   * Tells Docker Compose to open `./backend/Dockerfile` on your laptop and build the image locally so you can test code changes in seconds without pushing/pulling to the cloud.
2. **Registry / Release Mode (`image: <user>/opsticket-backend:v1`):**
   * Once `Dockerfile`s are built and pushed to **Docker Hub** or **AWS ECR**, all 3 services (`database`, `backend`, `frontend`) can use `image:`. A server only needs that single `docker-compose.yml` file (with zero source code folders) to pull and run the entire stack.

### C. Why `docker-compose.yml` Is "Mini-AWS on Your Laptop"
In a cloud-native project, `docker-compose.yml` simulates the cloud offline on your laptop for `$0.00`. When you move to production with **Terraform + AWS**, AWS services replace `docker-compose.yml` while your **`Dockerfile`s** still build the actual container images:

| The Problem You Are Solving | 💻 On Your Laptop (`docker-compose.yml`) | ☁️ In the Cloud (`terraform/` + AWS) |
| :--- | :--- | :--- |
| **Isolating Public vs. Private Traffic** | `networks:` (`frontend-net` vs. `backend-net`) | **AWS VPC** (Public Subnets vs. Private Subnets + **Security Groups**) |
| **Keeping Database Data Safe & Backed Up** | `database:` service + `volumes: postgres_data` | **Amazon RDS** (Managed PostgreSQL with persistent storage & automated backups) |
| **Self-Healing If the App Crashes at 3 AM** | `restart: unless-stopped` + `healthcheck:` | **AWS ECS Service / Auto Scaling + ALB Health Checks** (replaces unhealthy tasks automatically) |
| **Single Front Door for Users** | `frontend:` exposing port `80` (Nginx `/api/` proxy) | **Application Load Balancer (ALB)** on port `80`/`443` |
| **Injecting Passwords Safely** | `.env` file (`${DB_PASSWORD}`) | **AWS Secrets Manager / SSM Parameter Store** |
| **The Actual App Code Inside the Box** | Built from **`backend/Dockerfile`** & **`frontend/Dockerfile`** | **Exact same `Dockerfile`s!** (Built in GitHub Actions & pushed to **AWS ECR**) |

---

## 2. Why Every Runtime Setting Exists ("What Breaks at 3:00 AM If Removed?")

| Setting | Plain-English Role | What Breaks If You Remove It? |
| :--- | :--- | :--- |
| **`restart: unless-stopped`** | **The 3:00 AM Sleep Saver** | Docker defaults to `restart: "no"`. If Postgres or Node crashes at 3 AM (or the server reboots), the container stays dead (`Exited`) until a human wakes up and manually restarts it. |
| **`healthcheck:` + `condition: service_healthy`** | **Turned On vs. Actually Ready** | Plain `depends_on` only checks that the container *started* (`0.1s`), not that PostgreSQL finished loading (`4s`). Without `service_healthy`, `backend` runs `npm run migrate` too early and crashes with `ECONNREFUSED`. |
| **`volumes: postgres_data:`** | **Disposable Container, Permanent Data** | Containers have amnesia. Without a volume, running `docker compose down` or upgrading the Postgres image wipes out every registered user and support ticket. |
| **`networks:` (`frontend-net` / `backend-net`)** | **Containing a Break-In (Blast Radius)** | Without custom networks, all containers sit in one shared room. If a hacker compromises `frontend`, they can connect directly to `database:5432`. |
| **`security_opt: no-new-privileges:true`** | **Blocking Admin Takeover** | Prevents any process or attacker inside a container from using `sudo` or `setuid` binaries to escalate privileges to `root`. |
| **`tini` (in `backend` vs. `frontend`)** | **Clean Shutdown Manager (PID 1)** | Needed in `backend` because Node.js ignores `docker stop` (`SIGTERM`) when running as PID 1. **Not needed in `frontend`** because Stage 2 runs **Nginx**, a native Linux C daemon built to handle PID 1 shutdowns automatically. |

---

## 3. Startup Orchestration: `depends_on` vs. `condition: service_healthy`

```mermaid
flowchart LR
    DB["1. database starts\nRuns pg_isready every 10s"] -->|"Status: (healthy)"| BE["2. backend starts\nRuns npm run migrate + /health"]
    BE -->|"Status: (healthy)"| FE["3. frontend starts\nOpens http://localhost (Port 80)"]
```

1. **`database`** starts first and runs `pg_isready -U postgres -d opsticket`.
2. **`backend`** waits at a red light (`condition: service_healthy`) until `database` is `(healthy)`, then runs database migrations (`npm run migrate`) and starts the Express API (`/health`).
3. **`frontend`** waits until `backend`'s `/health` check returns `200 OK` (`healthy`) before serving traffic.

---

## 4. Docker Networking Deep-Dive

### A. How `DB_HOST: database` Works Without an IP Address (Docker Internal DNS)
* Container private IP addresses (e.g., `172.18.0.2`) change every time a container is recreated, so hardcoding IPs breaks.
* When you define custom networks (`backend-net`, `frontend-net`), Docker activates an **embedded internal DNS server** (`127.0.0.11`).
* When `backend` connects to `DB_HOST: database` (or when Nginx proxies `/api/` to `http://backend:3000`), Docker's internal DNS automatically resolves the service name to the container's current private IP—just like an **AWS Route 53 Private Hosted Zone** inside a VPC!

### B. Why `backend` Plugs Into BOTH Networks (And Why `database` & `backend` Have No `ports:`)
* **`frontend`** $\rightarrow$ plugged only into `frontend-net` (exposes `'127.0.0.1:80:8080'` as the single front door).
* **`database`** $\rightarrow$ plugged only into `backend-net` (**no `ports:` exposed to host**).
* **`backend`** $\rightarrow$ plugged into **both** `frontend-net` and `backend-net` (**no `ports:` exposed to host**).
* **Why no `ports:` on `database` or `backend`?** Because `ports:` only opens a door from the outside host machine into a container. Container-to-container traffic (`frontend` $\rightarrow$ `backend:3000` and `backend` $\rightarrow$ `database:5432`) travels privately over `frontend-net` and `backend-net` without ever needing host `ports:`!

### C. The 4 Docker Network Drivers (`driver: bridge` and Friends)

| Driver | Plain-English Analogy | How It Works & When to Use It |
| :--- | :--- | :--- |
| **`bridge`** *(Our Choice)* | **A Private Wi-Fi Router / Mini-VPC inside your machine.** | Creates an isolated virtual network on a single host. Containers on the same bridge can talk to each other by name, while being blocked from other bridges. Used in **95% of Docker Compose projects**. |
| **`host`** | **Plugging straight into your laptop's wall socket with no router.** | Removes network isolation between the container and your host OS (shares the host's IP and ports directly). Fast, but less secure and causes port conflicts if two containers need port 80. |
| **`none`** | **Airplane Mode / Air-Gapped Vault.** | Completely disables networking inside the container (only has a loopback `127.0.0.1` interface; zero internet or container-to-container access). Used for isolated batch/crypto jobs. |
| **`overlay`** | **A VPN Tunnel Across Multiple Cloud Servers.** | Connects containers running on **Server A** with containers running on **Server B** as if they were on the same local network. Used in multi-node clusters (**Docker Swarm / Kubernetes**). |

---

## 5. Docker Hub vs. AWS ECR & What Is Docker Swarm?

### A. Docker Hub vs. AWS ECR (Cloud Image Warehouses)
Just like **GitHub** stores your **source code**, **Docker Hub** and **AWS ECR** store your **built Docker images**:

| Feature | 🐳 Docker Hub (`hub.docker.com`) | ☁️ AWS ECR (Elastic Container Registry) |
| :--- | :--- | :--- |
| **What is it?** | The world's default public app store for Docker images. | AWS's private Docker image warehouse built directly into your AWS account. *(AWS also has a public version at `gallery.ecr.aws`).* |
| **Pricing (Free Tier?)** | **100% Free Personal Plan** (No credit card required): Includes **unlimited public repositories** + **1 free private repository**. | ~`$0.10` per GB/month (or `$0.00` when cleaned up after testing). |
| **Commands used?** | `docker login`, `docker build`, `docker push`, `docker pull` | **Exact same commands!** (`docker login`, `docker build`, `docker push`, `docker pull`) |
| **How do you authenticate?** | Docker Hub Username + Personal Access Token (PAT). | **Zero stored passwords in AWS!** EC2/ECS servers use an **IAM Role Badge**, and GitHub Actions uses **OIDC**. |
| **Does `docker push` auto-create the repo?** | **Yes**—pushing `leospe24/myapp:v1` creates the repository automatically. | **No**—you must create the empty ECR repository in Terraform (`aws_ecr_repository`) *before* pushing! |
| **When do companies use it?** | Pulling official public base images (`postgres`, `node`, `nginx`) or sharing open-source/portfolio images. | Storing **private company code** when deploying to AWS (EC2, ECS, EKS). |

### B. What Is Docker Swarm? (The 3-Step Ladder)
1. **`docker run`:** Runs **1 container** on **1 server**.
2. **`Docker Compose`:** Runs **multiple containers** (`frontend` + `backend` + `database`) on **1 single server**.
3. **`Docker Swarm`:** Built-in Docker mode (`docker swarm init`) that links **multiple servers** (e.g., 3 EC2 instances) into a team using your existing `docker-compose.yml` file and the **`overlay`** network driver. If Server #1 dies, Swarm automatically moves its containers to Server #2. *(In larger enterprises, **AWS ECS** and **Kubernetes** are used more commonly than Swarm for multi-server clusters).*

---

## 6. Hands-On Commands to Explore These Concepts Locally

When the stack is running (`docker compose up -d --build`), use these commands to see the concepts above in action:

```bash
# 1. Watch all 3 containers transition from (health: starting) -> (healthy)
docker compose ps

# 2. List the custom bridge networks created by Compose
docker network ls

# 3. Inspect which containers are plugged into backend-net vs. frontend-net
docker network inspect opsticket_backend-net
docker network inspect opsticket_frontend-net

# 4. Prove network isolation:
#    Backend CAN reach database (succeeds):
docker compose exec backend nc -zv database 5432
#    Frontend CANNOT reach database (fails / unknown host!):
docker compose exec frontend nc -zv database 5432

# 5. Inspect the persistent PostgreSQL volume on disk
docker volume ls
docker volume inspect opsticket_postgres_data
```
