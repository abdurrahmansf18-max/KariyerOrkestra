FROM python:3.12-slim-bookworm
WORKDIR /app
RUN --mount=type=secret,id=ca \
    if test -s /run/secrets/ca; then export PIP_CERT=/run/secrets/ca; fi; \
    pip install --no-cache-dir 'jsonschema[format-nongpl]==4.25.1'
USER 65532:65532
ENV PYTHONDONTWRITEBYTECODE=1
ENTRYPOINT ["python", "sozlesme/dogrula.py"]
