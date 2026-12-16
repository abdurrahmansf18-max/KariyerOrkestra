FROM node:22-bookworm-slim AS deps
WORKDIR /app
COPY package*.json ./
RUN --mount=type=secret,id=ca \
    if test -s /run/secrets/ca; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca; fi; \
    npm ci --no-audit --no-fund

FROM deps AS build
ENV NEXT_TELEMETRY_DISABLED=1
RUN --mount=type=bind,target=/src cp -r /src/src /src/*.mjs /src/tsconfig.json . && npm run build

FROM node:22-bookworm-slim
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
RUN --mount=type=bind,from=build,source=/app/.next,target=/out \
    cp -a /out/standalone/. . && cp -r /out/static .next/ && chmod -R a+rX /app
USER node
CMD ["node","server.js"]
