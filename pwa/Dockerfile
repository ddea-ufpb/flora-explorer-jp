# Imagem da PWA: build do Vite servido pelo nginx, que também repassa as APIs e as fotos (mesma
# origem). Contexto: a pasta pwa/.
#   docker build -t flora-pwa pwa
FROM node:24-alpine AS build
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

FROM nginxinc/nginx-unprivileged:1.28-alpine
LABEL org.opencontainers.image.source="https://github.com/ddea-ufpb/flora-explorer-jp" \
      org.opencontainers.image.description="Flora Explorer JP - PWA" \
      org.opencontainers.image.licenses="MIT"
# Só estas variáveis são trocadas no modelo; as do nginx ($uri, $host...) ficam intactas.
ENV NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1 \
    NGINX_ENVSUBST_FILTER="^(FOTOS_BUCKET|NGINX_LOCAL_RESOLVERS)$" \
    FOTOS_BUCKET=flora-fotos
COPY nginx/cabecalhos.inc /etc/nginx/cabecalhos.inc
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /src/dist /usr/share/nginx/html
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8000/saude"]
