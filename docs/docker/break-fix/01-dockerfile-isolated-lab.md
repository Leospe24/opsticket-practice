# 01 — Isolated Dockerfile Lab: Building, Running & Inspecting Without Compose

This lab guide documents the hands-on workflow and core Docker CLI commands for building, running, inspecting, and troubleshooting individual `Dockerfile`s in isolation (before using `docker compose`).

---

## 1. Why Practice Isolated `Dockerfile` Runs First?

In production and Junior DevOps interviews, `docker compose` is a shortcut that runs multiple flags for you behind the scenes. Running a container directly from its `Dockerfile` teaches you:
1. The raw CLI flags (`-d`, `-p`, `--name`, `--add-host`, `-e`).
2. How to investigate when a container immediately exits (`docker ps -a` and `docker logs`).
3. How to inspect processes, files, and healthchecks inside a live container (`docker exec`).

---

## 2. Core Commands Practiced in This Session

### Step 1: Build the Image from a `Dockerfile` (`docker build`)
```bash
cd frontend
docker build -t opsticket-frontend-lab:v1 ./
```
* **`-t opsticket-frontend-lab:v1`:** Tags the built image with a custom `name:version`.
* **`./`:** Tells Docker to use the `Dockerfile` and build context in the current directory.

### Step 2: Check Built Images & Layer History (`docker images` & `docker history`)
```bash
# Check image size on disk (DISK USAGE) vs compressed registry size (CONTENT SIZE)
docker images opsticket-frontend-lab:v1

# Inspect every Dockerfile instruction layer from bottom (oldest) to top (newest)
docker history opsticket-frontend-lab:v1
```

### Step 3: Run the Container in Isolation (`docker run`)
```bash
docker run -d -p 8080:8080 --add-host backend:127.0.0.1 --name my-frontend opsticket-frontend-lab:v1
```
* **`-d` (Detached):** Runs the container in the background so your terminal stays free.
* **`-p 8080:8080` (Port Mapping):** Maps host port `8080` (left) to container port `8080` (right).
* **`--add-host backend:127.0.0.1`:** Injects a dummy `/etc/hosts` entry for `backend` so Nginx's `proxy_pass http://backend:3000;` in `nginx.conf` boots cleanly when testing the frontend container solo without a running backend container.
* **`--name my-frontend`:** Assigns a human-readable container name.

### Step 4: Check Running vs. Stopped Containers (`docker ps` vs. `docker ps -a`)
```bash
# Lists ONLY currently running (Up) containers
docker ps

# Lists ALL containers (including crashed / Exited containers!)
docker ps -a
```

### Step 5: Read Container Startup & Crash Logs (`docker logs`)
```bash
docker logs my-frontend
```

### Step 6: Run Diagnostic Commands Inside a Live Container (`docker exec`)
```bash
# 1. Verify the active Linux user/group (proves USER 101:101 worked)
docker exec my-frontend id
# Output: uid=101(nginx) gid=101(nginx) groups=101(nginx)

# 2. Verify compiled static files exist inside Nginx (proves COPY --from=builder worked)
docker exec my-frontend ls -la /usr/share/nginx/html

# 3. Manually test a HEALTHCHECK command inside the container (without --no-verbose)
docker exec my-frontend wget --tries=1 --spider http://127.0.0.1:8080/
```

### Step 7: Stop and Remove the Container (`docker stop` & `docker rm`)
```bash
docker stop my-frontend
docker rm my-frontend
```
