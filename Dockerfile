ARG ASSETS=bundled
FROM node:24-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca; fi; npm ci
COPY frontend/ ./
RUN npm run build

FROM scratch AS bundled
COPY --from=ui /ui/dist/ /

# Supply an already type-checked bundle as a named context on small builders.
FROM ${ASSETS} AS assets
FROM python:3.12-slim
RUN --mount=type=bind,target=/src \
    --mount=type=bind,from=assets,target=/assets \
    --mount=type=secret,id=ca \
    set -eu; \
    if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; \
    pip install --no-cache-dir --no-compile -r /src/requirements.txt; \
    useradd -m -u 10001 demo; \
    mkdir -p /data /app/backend /app/frontend/dist; \
    cp /src/backend/*.py /app/backend/; \
    cp /src/gemini.py /src/embeddings.py /src/synthetic_regulations.py /app/; \
    cp /assets/*.js /assets/*.css /assets/*.woff2 /assets/index.html /app/frontend/dist/; \
    chmod -R a+rX /app; chown demo /data
WORKDIR /app
ENV HOST=0.0.0.0 PORT=8080 NIYAM_DATA=/data PYTHONDONTWRITEBYTECODE=1
USER demo
EXPOSE 8080
CMD ["python","-m","backend.server"]
