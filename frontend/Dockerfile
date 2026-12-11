FROM node:24-alpine AS build
WORKDIR /ui
COPY package*.json ./
ARG BUILD_CA=/etc/ssl/certs/ca-certificates.crt
RUN --mount=type=secret,id=build_ca NODE_EXTRA_CA_CERTS="$BUILD_CA" npm ci
COPY . .
# Restored checkouts may have private file modes. Only the generated public
# document root becomes readable; backend secrets are outside this build context.
RUN npm run build && chmod -R a+rX dist

FROM nginxinc/nginx-unprivileged:stable-alpine
COPY --from=build /ui/dist /usr/share/nginx/html
