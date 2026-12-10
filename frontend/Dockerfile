FROM node:24-alpine AS build
WORKDIR /ui
COPY package*.json ./
ARG BUILD_CA=/etc/ssl/certs/ca-certificates.crt
RUN --mount=type=secret,id=build_ca NODE_EXTRA_CA_CERTS="$BUILD_CA" npm ci
COPY . .
RUN npm run build

FROM nginxinc/nginx-unprivileged:stable-alpine
COPY --from=build /ui/dist /usr/share/nginx/html
