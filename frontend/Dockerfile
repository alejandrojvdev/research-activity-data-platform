ARG NODE_BASE_IMAGE=docker.io/library/node:22-alpine
ARG NGINX_BASE_IMAGE=docker.io/library/nginx:1.27-alpine

FROM ${NODE_BASE_IMAGE} AS build

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install

COPY frontend/ ./
RUN npm run build

FROM ${NGINX_BASE_IMAGE}

COPY infra/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /frontend/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
