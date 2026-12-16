FROM python:3.12-slim-bookworm
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    latexmk lmodern texlive-fonts-recommended texlive-lang-european texlive-latex-extra \
    && rm -rf /var/lib/apt/lists/*
RUN --mount=type=secret,id=ca \
    if test -s /run/secrets/ca; then export PIP_CERT=/run/secrets/ca; fi; \
    pip install --no-cache-dir 'jsonschema[format-nongpl]==4.25.1' jinja2==3.1.6 python-docx==1.2.0 pymupdf==1.26.5
WORKDIR /app
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 TZ=Europe/Istanbul SOURCE_DATE_EPOCH=1609459200 FORCE_SOURCE_DATE=1
RUN mkdir /veri && chown 10001:10001 /veri
USER 10001:10001
COPY --chmod=u=rwX,go=rX sozlesme sozlesme
COPY --chmod=u=rwX,go=rX araclar/ortak.py .
COPY --chmod=u=rwX,go=rX araclar/cv-profil/ .
CMD ["python","-m","src.app"]
