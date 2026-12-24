FROM debian:bookworm-slim AS browser

ARG TARGETARCH
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl unzip \
    && rm -rf /var/lib/apt/lists/*

# Verify the release archive for the target Linux architecture.
RUN set -eu; \
    version=158.0.1-beta.41; \
    case "$TARGETARCH" in \
        arm64) arch=arm64; sha=60e25f6eb95e13d9ec655bc02913d51057e669cb31542e6ace9d2190ab5380af ;; \
        amd64) arch=x86_64; sha=3f2eb1d0451fa58e45e43e55f5e6181565069791ae60c0574f0ceb1f01341c33 ;; \
        *) echo "Unsupported Camoufox architecture: $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    curl -fsSL --retry 3 -o /tmp/camoufox.zip \
        "https://github.com/daijro/camoufox/releases/download/v${version}/camoufox-${version}-lin.${arch}.zip"; \
    echo "$sha  /tmp/camoufox.zip" | sha256sum -c -; \
    unzip -q /tmp/camoufox.zip -d /opt/camoufox; \
    chmod +x /opt/camoufox/camoufox; \
    rm /tmp/camoufox.zip

FROM python:3.13-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /usr/local/bin/uv
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bubblewrap ca-certificates fonts-dejavu-core libasound2 libavcodec59 libdbus-glib-1-2 \
        libgtk-3-0 libx11-xcb1 libxt6 openbox \
        slirp4netns tigervnc-standalone-server x11-utils xauth xfonts-base xvfb \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project \
    && .venv/bin/python -c 'from camoufox.fpgen_model import ensure_fpgen_model; ensure_fpgen_model()'
RUN mkdir -p /opt/chrysalis && printf 'nameserver 10.0.2.3\n' > /opt/chrysalis/resolv.conf
ENV PATH="/app/.venv/bin:$PATH" \
    CAMOUFOX_EXECUTABLE_PATH="/opt/camoufox/camoufox" \
    CHRYSALIS_BROWSER_SANDBOX=1 \
    PYTHONUNBUFFERED=1
COPY --from=browser /opt/camoufox /opt/camoufox
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --no-proxy-headers"]
