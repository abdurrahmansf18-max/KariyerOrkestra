# syntax=docker/dockerfile:1.14
FROM python:3.12-slim-bookworm AS sistem
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ca-certificates git latexmk lmodern \
        texlive-fonts-recommended texlive-lang-european texlive-latex-extra \
    && rm -rf /var/lib/apt/lists/*

FROM sistem AS bagimliliklar
ARG UV_VERSION=0.13.9
RUN --mount=type=secret,id=pypi_ca,required=false \
    if test -s /run/secrets/pypi_ca; then export PIP_CERT=/run/secrets/pypi_ca; fi; \
    python -m pip install --no-cache-dir "uv==$UV_VERSION"
WORKDIR /opt/cvo-deps
COPY cv-orkestra/sunucu/pyproject.toml cv-orkestra/sunucu/uv.lock ./
ENV UV_PROJECT_ENVIRONMENT=/opt/cvo-venv \
    UV_PYTHON_DOWNLOADS=never \
    PATH=/opt/cvo-venv/bin:$PATH
RUN --mount=type=secret,id=pypi_ca,required=false \
    if test -s /run/secrets/pypi_ca; then export SSL_CERT_FILE=/run/secrets/pypi_ca; fi; \
    uv sync --locked --no-dev --no-install-project --no-cache

FROM sistem AS web
WORKDIR /app
COPY --from=bagimliliklar /opt/cvo-venv /opt/cvo-venv
COPY --chmod=u=rwX,go=rX cv-orkestra/sunucu/src/ /app/src/
ENV PATH=/opt/cvo-venv/bin:$PATH \
    PYTHONPATH=/app/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp \
    TZ=Europe/Istanbul \
    CV_ORKESTRA_VERI=/veri \
    CV_ORKESTRA_MOD=planli
EXPOSE 8080
CMD ["python", "-m", "cv_orkestra.staj_web", "--host", "0.0.0.0", "--port", "8080"]
