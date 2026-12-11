# syntax=docker/dockerfile:1
#
# One image, one server for all three Claudia apps (computes, composes, creates; D430).
# CLAUDIA_APP limits a container to one app (see docker/entrypoint.sh).
#
#   docker build -t claudia-server .
#   docker run -p 8765:8765 -v claudia:/data claudia-server                                    # all three apps
#   docker run -p 8765:8765 -v claudia-composes:/data -e CLAUDIA_APP=composes claudia-server   # composes only
#   docker build --build-arg WITH_OPENVINO=true -t claudia-server:ai .                        # with --ai-model-dir support

# ---- web: the Nuxt single-page app, built to static files --------------------------------------
# It links the layout library (../layout, D902), so the library's sources are copied too (not a node_modules of the
# build machine's); `npm ci` installs the library's own dependencies (web's postinstall), and `npm run build` copies
# the pinned HarfBuzz WebAssembly into the app (D903).
FROM node:22-bookworm-slim AS web
WORKDIR /build/web
COPY layout/package.json layout/package-lock.json layout/tsconfig.json /build/layout/
COPY layout/src/ /build/layout/src/
COPY layout/scripts/ /build/layout/scripts/
COPY web/package.json web/package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY web/ ./
RUN npm run build

# ---- python: the workspace packages and their locked dependencies, in one virtual environment --
FROM python:3.14-slim-bookworm AS python
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY packages packages
# WITH_OPENVINO=true adds the language model runtime for the server's --ai-model-dir option (large; off by
# default).
ARG WITH_OPENVINO=false
RUN --mount=type=cache,target=/root/.cache/uv \
    set -- --locked --no-dev --no-editable --package claudia-server; \
    if [ "$WITH_OPENVINO" = "true" ]; then set -- "$@" --extra openvino; fi; \
    uv sync "$@"
# The starter set of open fonts (D905) ships inside claudia_fonts since D500: nothing to fetch for it.
# The hyphenation patterns, pinned the same way (D913): what the clients hyphenate with.
RUN /app/.venv/bin/python -m claudia_server.hyphenation fetch /app/hyphenation
# The German and English language packages of the writing tools (D1855), built from the sources the lock pins;
# OpenThesaurus is taken as it is on the day the image is built and its SHA-256 written into the package (D1853).
# The downloaded sources stay in this stage.
RUN /app/.venv/bin/python -m claudia_language build /app/languages --sources /tmp/language-sources

# ---- runtime ----------------------------------------------------------------------------------
FROM python:3.14-slim-bookworm
RUN groupadd --system --gid 10001 claudia \
    && useradd --system --uid 10001 --gid claudia --no-create-home claudia \
    && mkdir -p /data/documents /data/state \
    && chown -R claudia:claudia /data

COPY --from=python /app/.venv /app/.venv
COPY --from=web /build/web/.output/public /app/web
COPY --from=python /app/hyphenation /app/hyphenation
COPY --from=python /app/languages /app/languages
COPY --chmod=755 docker/entrypoint.sh /app/entrypoint.sh
COPY docker/healthcheck.py /app/healthcheck.py

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    CLAUDIA_STATE_DIR=/data/state \
    CLAUDIA_LANGUAGES_DIR=/app/languages

USER 10001:10001
WORKDIR /data
# /data/documents: the documents, each sealed (encrypted) by its people's passwords;
# /data/state: the server's own TLS certificate. Use one volume per running app.
VOLUME /data
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "/app/healthcheck.py"]

ENTRYPOINT ["/app/entrypoint.sh"]
