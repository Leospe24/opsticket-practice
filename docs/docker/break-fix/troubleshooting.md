# 🛠️ Hands-On Break & Fix Troubleshooting Log (`docs/docker/break-fix/`)

This file records the real-time issues encountered while running and testing `Dockerfile`s and containers in isolation—documenting the exact symptom, diagnostic commands used, root cause, and fix.

---

## Issue #01 — `docker images opsticket-backen:v1` Returns an Empty Table
* **Stage:** Inspecting built image size (`docker images <name>`)
* **Symptom:**
  ```text
  $ docker images opsticket-backen:v1
  IMAGE   ID             DISK USAGE   CONTENT SIZE   EXTRA
  ```
* **Root Cause:**
  When passing an image name argument to `docker images`, Docker performs an exact filter match. A small typo (`opsticket-backen:v1` missing the `d` in `backend`) causes Docker to return 0 matching rows without printing an error message.
* **Fix:**
  Ran `docker images opsticket-backend:v1` (or plain `docker images` with no filter to list all images):
  ```text
  IMAGE                  ID             DISK USAGE   CONTENT SIZE   EXTRA
  opsticket-backend:v1   7efde7d63ed6        266MB         64.5MB
  ```

---

## Issue #02 — `docker ps` Is Empty Immediately After `docker run -d` (`host not found in upstream "backend"`)
* **Stage:** Running `frontend/Dockerfile` in isolation (`docker run -d -p 8080:8080 --name my-frontend opsticket-frontend-lab:v1`)
* **Symptom:**
  `docker run -d` printed a container ID without error, but running `docker ps` 1 second later showed an empty table (`0` running containers).
* **Diagnostic Steps Used:**
  1. Ran `docker ps -a` to reveal stopped/crashed (`Exited`) containers.
  2. Ran `docker logs my-frontend` to inspect the crash output:
     ```text
     2026/11/18 12:42:35 [emerg] 1#1: host not found in upstream "backend" in /etc/nginx/conf.d/default.conf:14
     nginx: [emerg] host not found in upstream "backend" in /etc/nginx/conf.d/default.conf:14
     ```
* **Root Cause:**
  1. Plain `docker ps` only displays `Up` containers; crashed containers only appear in `docker ps -a`.
  2. Line 14 of `frontend/nginx.conf` contains `proxy_pass http://backend:3000;`. On startup, Nginx attempts to resolve the hostname `backend` via DNS. Because `my-frontend` was started in isolation (without a `backend` container or Docker Compose network), DNS resolution failed and Nginx immediately exited.
* **Fix (For Solo Frontend Container Testing):**
  Removed the exited container (`docker rm my-frontend`) and passed `--add-host backend:127.0.0.1` so Nginx could resolve `backend` and boot solo:
  ```bash
  docker rm my-frontend
  docker run -d -p 8080:8080 --add-host backend:127.0.0.1 --name my-frontend opsticket-frontend-lab:v1
  ```

---

## Issue #03 — Container Shows `Up (unhealthy)` When `HEALTHCHECK` Uses `http://localhost:8080/` (IPv6 `[::1]` vs. IPv4 `127.0.0.1`)
* **Stage:** Verifying `HEALTHCHECK` status in `docker ps` on `my-frontend`
* **Symptom:**
  The container stayed running (`Up 6 minutes`), and `http://localhost:8080` loaded in the browser, but `docker ps` reported:
  ```text
  STATUS: Up 6 minutes (unhealthy)
  ```
* **Diagnostic Steps Used:**
  Ran the `HEALTHCHECK`'s `wget` command directly inside the container using `docker exec` (removing `--no-verbose` to view the error), and compared `localhost` against `127.0.0.1`:
  ```text
  $ docker exec my-frontend wget --tries=1 --spider http://localhost:8080/
  Connecting to localhost:8080 ([::1]:8080)
  wget: can't connect to remote host: Connection refused

  $ docker exec my-frontend wget --tries=1 --spider http://127.0.0.1:8080/
  Connecting to 127.0.0.1:8080 (127.0.0.1:8080)
  remote file exists
  ```
* **Root Cause (`localhost` vs. `127.0.0.1` and `wget` vs. `curl`):**
  1. In `/etc/hosts`, `localhost` maps to both IPv4 (`127.0.0.1`) and IPv6 (`::1`).
  2. In Alpine Linux, BusyBox `wget` resolves `localhost` to IPv6 (`[::1]:8080`) first.
  3. However, `frontend/nginx.conf` has `listen 8080;` (IPv4 only, without `listen [::]:8080;`).
  4. Unlike `curl` (which automatically falls back to IPv4 `127.0.0.1` when IPv6 `[::1]` refuses connection), Alpine's lightweight BusyBox `wget` does **not** fall back—it fails immediately with `Connection refused`!
* **Fix:**
  Updated `http://localhost:...` to explicit IPv4 **`http://127.0.0.1:...`** in `frontend/Dockerfile`, `backend/Dockerfile`, and `docker-compose.yml`:
  ```dockerfile
  HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
      CMD [ "wget", "--no-verbose", "--tries=1", "--spider", "http://127.0.0.1:8080/" ]
  ```
  Rebuilt and restarted `my-frontend` $\rightarrow$ `docker ps` transitioned cleanly to **`Up (healthy)`**!

---

## Issue #04 — `502 Bad Gateway` & `backend` Stuck in `Restarting (1)` After Changing `DB_PASSWORD` (Postgres Existing Volume Trap)
* **Stage:** Live Docker Compose Break & Fix Drill (`DB_PASSWORD=wrongpassword docker compose up -d backend`)
* **Symptoms:**
  1. `docker compose ps` showed `opsticket-frontend-1` and `opsticket-database-1` as `Up (healthy)`, while `opsticket-backend-1` looped in `Restarting (1)`.
  2. `curl -i http://127.0.0.1/api/health` returned **`HTTP/1.1 502 Bad Gateway`** (`Server: nginx/1.27.5`).
  3. `docker compose logs --tail=25 backend` printed:
     ```text
     > knex migrate:latest
     Using environment: production
     error: password authentication failed for user "postgres"
     ```
* **Root Cause:**
  1. **`502 Bad Gateway`** means Nginx (reverse proxy) is healthy, but its upstream target (`backend:3000`) is crashing before opening port `3000`.
  2. **The PostgreSQL Volume Password Trap:** Even when `database` is recreated with a new `POSTGRES_PASSWORD`, the official `postgres` Docker image **only applies `POSTGRES_PASSWORD` on its very first boot when `/var/lib/postgresql/data` (`postgres_data` volume) is empty**. Changing `DB_PASSWORD` later updates `backend`, but does **not** change the password inside the existing Postgres volume—causing authentication failure!
* **Fix:**
  Restored `backend` and `database` to use the matching `.env` credentials:
  ```bash
  docker compose up -d
  ```
  All 3 containers returned to `Up (healthy)` and `curl -i http://127.0.0.1/api/health` returned `HTTP/1.1 200 OK` (`{"status":"UP","database":"CONNECTED"}`). *(Note: To legitimately rotate a PostgreSQL password on an existing volume, run `ALTER USER postgres WITH PASSWORD '...';` inside `psql` before updating `.env`!)*
