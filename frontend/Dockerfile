# syntax=docker/dockerfile:1

# build stage
FROM node:24-alpine AS builder

WORKDIR /app

# Copy only dependency files first for better layer caching
COPY package.json yarn.lock ./
RUN yarn install --frozen-lockfile --production=false && yarn cache clean

# Copy rest of source
COPY . .
# build into /app/dist
RUN yarn build

# development stage
FROM builder AS development
CMD ["yarn", "dev", "--host", "0.0.0.0", "--port", "8091"]

# production stage
FROM nginx:stable-alpine AS production
# Install gettext for envsubst (substitutes env vars in nginx.conf at runtime)
RUN apk add --no-cache gettext
COPY --from=builder /app/dist /usr/share/nginx/html
RUN rm /etc/nginx/conf.d/default.conf
# Copy as template; envsubst will generate the real conf at container start
COPY --from=builder /app/nginx.conf /etc/nginx/conf.d/nginx.conf.template
# Default backend host for k3s — override via env var in Helm/docker-compose
ENV NGINX_BACKEND_HOST=backend.giveandtake.svc.cluster.local:8090

EXPOSE 8091
EXPOSE 80
# Substitute NGINX_BACKEND_HOST in template, then start nginx
CMD ["/bin/sh", "-c", "envsubst '${NGINX_BACKEND_HOST}' < /etc/nginx/conf.d/nginx.conf.template > /etc/nginx/conf.d/nginx.conf && nginx -g 'daemon off;'"]
