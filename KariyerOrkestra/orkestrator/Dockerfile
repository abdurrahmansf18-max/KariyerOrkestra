FROM node:22-bookworm-slim AS cli
RUN --mount=type=secret,id=ca \
    if test -s /run/secrets/ca; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca; fi; \
    npm install -g @openai/codex@0.178.0 @anthropic-ai/claude-code@2.1.350 && codex --version && claude --version

FROM python:3.12-slim-bookworm
RUN --mount=type=secret,id=ca \
    if test -s /run/secrets/ca; then export PIP_CERT=/run/secrets/ca; fi; \
    pip install --no-cache-dir 'jsonschema[format-nongpl]==4.25.1' fastapi==0.121.3 uvicorn==0.38.0 httpx==0.28.1
WORKDIR /app
ENV PYTHONPATH=/app:/app/src HOME=/veri/oturumlar PYTHONDONTWRITEBYTECODE=1 TZ=Europe/Istanbul
RUN --mount=type=bind,from=cli,source=/usr/local,target=/cli --mount=type=bind,target=/build \
    mkdir /veri && chown 10001:10001 /veri && cp -a /cli/bin/node /cli/bin/claude /cli/bin/codex /usr/local/bin/ \
    && cp -a /cli/lib/node_modules /usr/local/lib/ && HOME=/tmp codex --version && HOME=/tmp claude --version \
    && cp -r /build/sozlesme /build/ajans /build/araclar/ortak.py /build/orkestrator/src /build/orkestrator/tests . && chmod -R a+rX /app
USER 10001:10001
CMD ["uvicorn","motor.app:app","--host","0.0.0.0","--port","8080","--no-access-log"]
