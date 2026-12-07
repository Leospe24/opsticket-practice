# Name: Frontend Dockerfile
# Description: Multi-stage Dockerfile for the OpsTicket React/Vite SPA served by unprivileged Nginx

# STAGE 1: Build React SPA Static Assets (Temporary Builder - Discarded in Final Image)

# Base Image: Lightweight Node 22 Alpine image nicknamed (alias) 'builder' for compiling React code
FROM node:22-alpine AS builder

# Working Directory: Create /app directory for the build process
WORKDIR /app

# Dependencies (Layer Caching + BuildKit Cache Mount): 
# 1. Copy package files first so source code edits don't invalidate the npm cache layer.
# 2. Run full 'npm ci' (including devDependencies like Vite required to compile the bundle).
COPY package*.json ./
RUN --mount=type=cache,target=/root/.npm \
    npm ci

# Compile Production Bundle:
# Copy React source files and compile static HTML/CSS/JS assets into /app/dist
COPY . .
RUN npm run build


# STAGE 2: Serve static Assets with Unprivileged Nginx (Final Production Image)

# Base Image: Official unprivileged Nginx Alpine image (runs as UID 101 on port 8080)
FROM nginxinc/nginx-unprivileged:1.27-alpine

# OS Security Patching:
# Temporary switch to numeric root (0:0) to patch Alpine OS packages against CVEs
USER 0:0
RUN apk upgrade --no-cache

# Copy Compiled Assets & Nginx Reverse Proxy Config:
# 1. Copy only compiled static files (/app/dist) from Stage 1 (discarding Node & node_modules).
# 2. Copy custom nginx.conf for React Router support and /api/ proxy forwarding.
COPY --chown=101:101 --from=builder /app/dist /usr/share/nginx/html
COPY --chown=101:101  nginx.conf /etc/nginx/conf.d/default.conf

# Non-Root Security & Port Documentation:
# Drop privileges back to the unprivileged nginx user (101:101) on port 8080
USER 101:101
EXPOSE 8080

# Container Healthcheck:
# Polls port 8080 every 30s using built-in wget (--spider checks HTTP 200 OK without saving files)
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD [ "wget", "--no-verbose", "--tries=1", "--spider", "http://127.0.0.1:8080/"]

# Startup: Run Nginx in the foreground so the container stays active
CMD [ "nginx", "-g", "daemon off;" ]