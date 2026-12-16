FROM node:22-bookworm-slim AS cli
RUN --mount=type=secret,id=ca \
    if test -s /run/secrets/ca; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca; fi; \
    npm install -g @openai/codex@0.178.0 @anthropic-ai/claude-code@2.1.350 && codex --version && claude --version

FROM python:3.12-slim-bookworm
COPY --from=cli /usr/local/bin/node /usr/local/bin/
COPY --from=cli /usr/local/lib/node_modules/@openai /usr/local/lib/node_modules/@openai
COPY --from=cli /usr/local/lib/node_modules/@anthropic-ai /usr/local/lib/node_modules/@anthropic-ai
COPY --from=cli /usr/local/bin/claude /usr/local/bin/claude
RUN --mount=type=secret,id=ca \
    if test -s /run/secrets/ca; then export PIP_CERT=/run/secrets/ca; fi; \
    pip install --no-cache-dir 'jsonschema[format-nongpl]==4.25.1' fastapi==0.121.3 uvicorn==0.38.0 httpx==0.28.1
RUN ln -s /usr/local/lib/node_modules/@openai/codex/bin/codex.js /usr/local/bin/codex && mkdir /veri && chown 10001:10001 /veri && codex --version && claude --version
WORKDIR /app
ENV PYTHONPATH=/app:/app/src HOME=/veri/oturumlar PYTHONDONTWRITEBYTECODE=1 TZ=Europe/Istanbul
USER 10001:10001
COPY --chmod=u=rwX,go=rX sozlesme sozlesme
COPY --chmod=u=rwX,go=rX araclar/ortak.py .
COPY --chmod=u=rwX,go=rX ajans ajans
COPY --chmod=u=rwX,go=rX orkestrator/ .
CMD ["uvicorn","motor.app:app","--host","0.0.0.0","--port","8080","--no-access-log"]
