# 03 — Docker Hub Registry, Disk Cleanup (`system df/prune`) & `OOMKilled` (`Exit Code 137`) Lab

This lab guide documents our hands-on exploration of Docker image inspection, reclaiming disk space safely without losing database volumes, pushing to Docker Hub vs. AWS ECR, live resource monitoring (`docker stats`), and diagnosing **`OOMKilled` (`Exit Code 137`)**.

---

## 1. Identifying Multiple Local Images & Inspecting Baked Configs

When multiple tagged images accumulate (`:test`, `:v1`, `:latest`, ECR URLs), use `--format` to view creation age and `docker inspect` to verify baked-in metadata:

```bash
# Show exact age and size of all opsticket images
docker images --format "table {{.Repository}}:{{.Tag}}\t{{.ID}}\t{{.CreatedSince}}\t{{.Size}}" | grep opsticket

# Verify the HEALTHCHECK baked inside a specific image (proves 127.0.0.1 IPv4 fix)
docker inspect --format '{{.Config.Healthcheck.Test}}' opsticket-frontend:latest
```

---

## 2. Auditing & Reclaiming Disk Space Safely (`docker system df` & `prune`)

```bash
# 1. Inspect disk space used by Images, Containers, Volumes, and Build Cache
docker system df
# Before cleanup: 44 Images (12.96GB) + 8 Containers (92MB) + 281 Build Cache (10.5GB) = ~23.5GB!

# 2. Safe cleanup: removes stopped containers, ALL unused images, networks, and build cache
# IMPORTANT: Do NOT add --volumes if you want to keep opsticket_postgres_data intact!
docker system prune -a

# 3. Verify disk space reclaimed (Volumes stayed 100% untouched!)
docker system df
```

* **Key Safety Rule:** `docker system prune -a` (without `--volumes`) safely reclaimed **`23.5 GB`** while keeping `opsticket_postgres_data` intact—verified by running `docker compose up -d --build` and confirming our user and support ticket remained in PostgreSQL!

---

## 3. Pushing to Docker Hub vs. AWS ECR

```bash
# 1. Authenticate to Docker Hub (browser/token login)
docker login

# 2. Tag local images using <dockerhub_username>/<repo>:<tag> (0.0s metadata alias)
docker tag opsticket-backend:latest <YOUR_USER>/opsticket-backend:v1
docker tag opsticket-frontend:latest <YOUR_USER>/opsticket-frontend:v1

# 3. Push both images to Docker Hub
docker push <YOUR_USER>/opsticket-backend:v1
docker push <YOUR_USER>/opsticket-frontend:v1
```

* **Key Difference Observed Hands-On vs. AWS ECR:**
  * **AWS ECR:** Strictly requires provisioning empty `aws_ecr_repository` resources in Terraform *before* running `docker push`.
  * **Docker Hub:** Automatically creates both public repositories on the very first `docker push`.

---

## 4. Live Resource Monitoring (`docker stats`) & `OOMKilled` (`Exit Code 137`)

### Real-Time Usage Snapshot
```bash
docker stats --no-stream
```
| Container | Actual RAM Used | Default Limit (Unbounded!) |
| :--- | :--- | :--- |
| `opsticket-frontend-1` (Nginx) | **`4.50 MiB`** | `15.48 GiB` (Full Host RAM) |
| `opsticket-backend-1` (Node/Express) | **`24.92 MiB`** | `15.48 GiB` (Full Host RAM) |
| `opsticket-database-1` (Postgres 16) | **`32.22 MiB`** | `15.48 GiB` (Full Host RAM) |

* **Why Unbounded Limits Are Dangerous in Production:** Without explicit memory limits (`deploy.resources.limits.memory`), a memory leak in one container can consume 100% of the server's RAM and crash PostgreSQL, Nginx, and SSH across the entire EC2 host!
* **How to Cap Resources in `docker-compose.yml`:**
  ```yaml
  deploy:
    resources:
      limits:
        cpus: "0.50"
        memory: 256M
  ```

### Triggering & Diagnosing `OOMKilled` (`Exit Code 137`)
```bash
# 1. Cap a container at 10MB RAM and attempt to allocate 50MB
docker run --name oom-test --memory=10m --memory-swap=10m alpine sh -c "head -c 50m /dev/zero | tail"

# 2. Observe STATUS: Exited (137)
docker ps -a --filter "name=oom-test"

# 3. Confirm via docker inspect that Linux's OOM Killer terminated the container
docker inspect --format 'OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}}' oom-test
# Output: OOMKilled=true ExitCode=137

# 4. Clean up test container and image
docker rm oom-test
docker rmi alpine:latest
```

* **Interview Quick Recall (`Exit Code 137`):**
  In Linux, `SIGKILL` is signal **`9`**, and `128 + 9 = 137`. Whenever you see **`Exited (137)`** in Docker, AWS ECS, or Kubernetes, check **`docker inspect`** (or `kubectl describe pod`) for **`OOMKilled=true`**—it means the container hit its memory limit and was killed by the Linux Kernel!
