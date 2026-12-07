# Name: Backend Dockerfile
# Description: Dockerfile for Backend Node.js application


# Base Image: Official lightweight Alpine Linux Node 22 image to minimize size and surface area for security vulnerabilities.
FROM node:22-alpine

# OS Patching & PID 1 Init System
# 1 apk upgrade patches base Alpine OS packages against known vulnerabilities and CVEs.
# 2 tini act as PID 1 to forward SIGTERM signals for graceful container shutdown
# hadolint ignore=DL3018
RUN apk upgrade --no-cache && \
    apk add --no-cache tini

# Environment & Working Directory:
# Enable production optimizations in Express/Node and create /app working directory for the application.
ENV NODE_ENV=production
WORKDIR /app

# Dependencies (Layer Caching + BuildKit Cache Mount):
# 1 Copy package files first so changes don't invalidate the dependency layer.
# 2 Use a BuildKit cache mount to speed up npm downloads without bloating final image size.
COPY package*.json ./
RUN --mount=type=cache,target=/root/.npm \
    npm ci --omit=dev

# Application Code & Non-Root Security (Least Privilege):
# Copy source files owned by UID 1000 (node user) and switch to non-root user for security best practices.
COPY --chown=1000:1000 . .
USER 1000

# Documentation: Indicates the container listens on TCP port 3000 internally for the backend API.
EXPOSE 3000

# Container Healthcheck: 
# Polls /health every 30s using built-in Alpine wget (--spider checks HTTP 200 OK without saving files to disk).
# Uses 127.0.0.1 instead of localhost so Alpine wget connects via IPv4 instead of IPv6 ([::1]).
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD [ "wget", "--no-verbose", "--tries=1", "--spider", "http://127.0.0.1:3000/health" ]

# Startup (PID 1 Init + Database Migration + Server Execution):
# 1 ENTRYPOINT runs tini as PID 1 to handle signal forwarding for graceful shutdowns.
# 2 CMD runs database migrations, then uses 'exec' to replace the shell with the Node so node receives SIGTERM directly.
ENTRYPOINT ["/sbin/tini", "--"]
CMD ["sh", "-c", "npm run migrate && exec node src/server.js"]