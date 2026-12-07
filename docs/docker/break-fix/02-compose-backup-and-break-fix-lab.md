# 02 — Docker Compose Lab: Network Isolation, Bash DB Backup/Restore & Live Outage Drill

This lab guide records our Session 1 hands-on verification of the upgraded 3-tier `docker-compose.yml`, Linux/Bash PostgreSQL backup & disaster recovery scripts, and a live `502 Bad Gateway` troubleshooting drill.

---

## 1. Strict 3-Tier Boot Verification (`docker compose up -d --build`)

With `healthcheck:` (using explicit IPv4 `127.0.0.1`) and `depends_on: condition: service_healthy`, Docker Compose brings up the 3 tiers in strict order:
1. `opsticket-database-1` $\rightarrow$ **`Healthy`** (`6.5s`)
2. `opsticket-backend-1` $\rightarrow$ **`Healthy`** (`11.6s`)
3. `opsticket-frontend-1` $\rightarrow$ **`Started` $\rightarrow$ `Up (healthy)`** (`11.9s`)

Only `frontend` exposes a host port (`127.0.0.1:80->8080/tcp`); `backend` (`3000/tcp`) and `database` (`5432/tcp`) remain completely internal.

---

## 2. Proving Two-Network Isolation With Linux Netcat (`nc -zv`)

```bash
# 1. Backend -> Database (SUCCEEDS on opsticket_backend-net: 172.21.0.0/16)
docker compose exec backend nc -zv database 5432
# Output: database (172.21.0.2:5432) open

# 2. Frontend -> Database (BLOCKED — frontend is isolated on opsticket_frontend-net)
docker compose exec frontend nc -zv database 5432
# Output: nc: bad address 'database'

# 3. Frontend -> Backend (SUCCEEDS on opsticket_frontend-net: 172.22.0.0/16)
docker compose exec frontend nc -zv backend 3000
# Output: backend (172.22.0.2:3000) open

# 4. End-to-End 3-Tier Check (Browser/Host -> Nginx -> Express -> PostgreSQL)
curl -i http://127.0.0.1/api/health
# Output: HTTP/1.1 200 OK -> {"status":"UP","database":"CONNECTED"}
```

* **Key Takeaway:** Because `frontend` and `database` live on completely separate virtual subnets (`172.22.x.x` vs. `172.21.x.x`), Docker's internal DNS for `frontend-net` does not even resolve the hostname `database`—mirroring Public vs. Private Subnets in an AWS VPC.

---

## 3. Linux/Bash PostgreSQL Backup & Disaster Recovery (`scripts/backup-db.sh` & `scripts/restore-db.sh`)

### Architecture & Real-World Use Cases
1. **Nightly Scheduled DR (`cron` + S3):** Protects self-hosted Docker/EC2 PostgreSQL databases (where AWS RDS automated snapshots are not present).
2. **Pre-Migration Safety Net:** Manual run right before risky `knex migrate:latest` schema changes.
3. **Cloud Database Migration:** Portable `.sql.gz` logical dumps can be restored directly into a brand-new **Amazon RDS** instance.
4. **Staging/Dev Cloning:** Reproducing data-specific bugs safely outside Production.

### Key Bash & PostgreSQL Engineering Patterns Used
* **`set -euo pipefail`:** Aborts immediately on errors (`-e`), undefined variables (`-u`), or failed commands inside a pipe (`-o pipefail`)—preventing `gzip` from silently saving an empty `0`-byte `.sql.gz` file if `pg_dump` crashes.
* **`docker compose exec -T`:** Disables interactive TTY allocation so the script works inside unattended `cron` jobs and CI/CD runners.
* **`pg_dump --clean --if-exists | gzip`:** Streams a zero-downtime SQL dump directly through `gzip` compression and prepends `DROP TABLE IF EXISTS` so restoring over an existing database never fails with `relation already exists`.
* **`find "$BACKUP_DIR" -type f -name "*.sql.gz" -mtime +$RETENTION_DAYS -delete`:** Automatically prunes backups older than 7 days so the server disk never hits 100%.
* **Argument & Confirmation Guardrails in `scripts/restore-db.sh`:**
  * `BACKUP_FILE="${1:-}"` + `if [[ -z "$BACKUP_FILE" || ! -f "$BACKUP_FILE" ]]` checks if the 1st argument is empty (`-z`) OR does not exist on disk (`! -f`) before proceeding (`exit 1`).
  * `read -rp` requires explicit human `"yes"` confirmation before overwriting live data (`exit 0` if cancelled).
  * `psql -v ON_ERROR_STOP=1` ensures PostgreSQL stops immediately if any SQL statement fails during restore.

### Live Disaster Recovery Drill Executed
```bash
# 1. Take a live backup (backups/ is listed in .gitignore)
chmod +x scripts/backup-db.sh scripts/restore-db.sh
./scripts/backup-db.sh
# -> ./backups/opsticket_20261206_234523.sql.gz (2.3K)

# 2. Verify Block 1 argument guardrail (missing file -> Usage + exit 1)
./scripts/restore-db.sh

# 3. Simulate disaster: wipe all tickets from PostgreSQL
docker compose exec database psql -U postgres -d opsticket -c "DELETE FROM tickets;"
# -> DELETE 1 (Browser at http://localhost shows 0 tickets)

# 4. Restore from backup (type 'yes' when prompted)
./scripts/restore-db.sh backups/opsticket_20261206_234523.sql.gz
# -> DROP TABLE / CREATE TABLE / COPY 1 -> Ticket restored live in browser!
```

---

## 4. Live Break & Fix Drill: `502 Bad Gateway` & `Restarting (1)` Outage

### Injecting the Failure (Without Editing `.env`)
```bash
# Temporarily override DB_PASSWORD for one Compose command only
DB_PASSWORD=wrongpassword docker compose up -d backend
```

### On-Call Investigation Commands
```bash
# 1. Inspect container health: backend enters Restarting (1) crash loop while frontend stays Up (healthy)
docker compose ps

# 2. Check user-facing endpoint: Nginx returns HTTP/1.1 502 Bad Gateway
curl -i http://127.0.0.1/api/health

# 3. Inspect backend logs: pinpoints exact root cause immediately
docker compose logs --tail=25 backend
# -> error: password authentication failed for user "postgres"
```

### Root Cause & Recovery
1. **`502 Bad Gateway` (`Server: nginx/1.27.5`):** Confirms the reverse proxy (`frontend`) is healthy, while the upstream service (`backend:3000`) is down/crashing.
2. **Postgres Existing Volume Trap:** Even though `database` was recreated with `DB_PASSWORD=wrongpassword`, PostgreSQL **only reads `POSTGRES_PASSWORD` once during initial empty-volume setup**—so the existing `postgres_data` volume kept the original `.env` password, rejecting `backend`'s `wrongpassword` during `knex migrate:latest`.
3. **Recovery:**
   ```bash
   docker compose up -d
   curl -i http://127.0.0.1/api/health
   # -> HTTP/1.1 200 OK {"status":"UP","database":"CONNECTED"}
   ```
