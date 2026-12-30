# ==============================================================================
# Stage 1: Compilación de Tailwind CSS (Standalone CLI, sin Node.js en prod)
# ==============================================================================
FROM debian:bookworm-slim AS tailwind-builder

ARG TARGETARCH
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN ARCH=$([ "$TARGETARCH" = "arm64" ] && echo "arm64" || echo "x64") \
    && curl -sSL "https://github.com/tailwindlabs/tailwindcss/releases/latest/download/tailwindcss-linux-${ARCH}" -o /usr/local/bin/tailwindcss \
    && chmod +x /usr/local/bin/tailwindcss

COPY templates/ ./templates/
COPY apps/ ./apps/
COPY static/src/ ./static/src/

RUN mkdir -p static/css \
    && tailwindcss -i ./static/src/input.css -o ./static/css/output.css --minify

# ==============================================================================
# Stage 2: Imagen de Producción Python / Django + Gunicorn + WhiteNoise
# ==============================================================================
FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    libjpeg62-turbo \
    libwebp7 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .
COPY --from=tailwind-builder /app/static/css/output.css /app/static/css/output.css

RUN chmod +x /app/docker/entrypoint.sh \
    && addgroup --system seewa \
    && adduser --system --ingroup seewa seewa \
    && mkdir -p /app/staticfiles /app/media \
    && chown -R seewa:seewa /app

USER seewa

EXPOSE 8000

ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["sh", "-c", "gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers ${GUNICORN_WORKERS:-3} --timeout 60 --access-logfile - --error-logfile -"]
