FROM node:22-bookworm-slim
WORKDIR /test
RUN --mount=type=secret,id=ca \
    if test -s /run/secrets/ca; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca; fi; \
    npm install --no-audit --no-fund playwright-core @sparticuz/chromium
RUN apt-get update && apt-get install -y --no-install-recommends libnss3 libatk-bridge2.0-0 libx11-6 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2 libcups2 libpango-1.0-0 libcairo2 fonts-liberation && rm -rf /var/lib/apt/lists/*
USER node
