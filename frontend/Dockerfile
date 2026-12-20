# Stage 1: build the Angular app
FROM node:24-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: nginx serves the static build and proxies /api to the PHP backend.
# API_UPSTREAM is rendered into the config at container start (envsubst template).
FROM nginx:1.27-alpine
ENV API_UPSTREAM=http://php-backend:80
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=5s --retries=6 CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1
