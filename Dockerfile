FROM node:24-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN --mount=type=secret,id=ca NODE_EXTRA_CA_CERTS=/run/secrets/ca npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; pip install --no-cache-dir -r requirements.txt && useradd -m -u 10001 demo && mkdir /data && chown demo /data
COPY --chown=demo:demo backend backend
COPY --chown=demo:demo gemini.py embeddings.py synthetic_regulations.py ./
COPY --from=ui --chown=demo:demo /ui/dist frontend/dist
ENV HOST=0.0.0.0 PORT=8080 NIYAM_DATA=/data PYTHONDONTWRITEBYTECODE=1
USER demo
EXPOSE 8080
CMD ["python","-m","backend.server"]
