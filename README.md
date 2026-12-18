# NiyamGraph

A local research workspace for exploring how fictional financial directions change over time. The Demo Financial Authority is fictional. The separate RBI archive requires human review. Never use this system to determine real obligations.

![Research workspace](docs/research.png)

[Source viewer](docs/source.png) · [Version comparison](docs/comparison.png) · [Mobile layout](docs/mobile.png) · [Validation and open work](DEVELOPMENT_STATUS.md)

## Run in a development environment

Use Python 3.12 and Node 24 in the cloud workspace. Dependency installation needs package registry access. All default runtime paths work offline.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
(cd frontend && npm ci && npm run build)
python -m backend.server
```

The server binds to 127.0.0.1 on port 8002. Keep the interface private. The alternative container build includes the UI, Python API and offline providers.

```sh
docker build -t niyamgraph:local .
docker run --rm -p 127.0.0.1:8002:8080 -v niyam-data:/data niyamgraph:local
```

The opening example uses Banks and 1 June 2025 on both clocks. Click a numbered citation, preview the original PDF, then compare versions. Ask “What about 2024-06-01?” or “Compare record retention 2022-06-01 and 2025-06-01”. Expand Knowledge date to reconstruct what was available earlier. Check the date and entity beside each answer. The controls apply to the next turn. Dates inside a question override the effective-date picker. Use complete ISO dates.

## Architecture and trust boundaries

- The React and TypeScript entry point in frontend/index.tsx composes the research, comparison, source and graph views. Fonts and icons are bundled. Browser storage keeps recent document terms, the latest 30 conversation snapshots and explicitly saved sessions, up to 15 turns per snapshot. Clear site data to remove them. Use a private profile and fictional queries only.
- backend/server.py exposes GET /api/catalog, /api/source, /api/preview, /api/file and /api/evaluate. Source routes require id and known. POST /api/seed accepts an empty JSON object. POST /api/ask takes q, entity, asof, known and optional previous and compare strings. JSON bodies are limited to 8 KiB. Logging omits questions and credentials. The server expects a trusted single user on loopback. There is no authentication or tenant isolation.
- backend/store.py deterministically emits 12 topics × 4 entities × 4 releases. Each release has stable paragraph numbers or a withdrawal notice. SHA-256 keys preserve originals. Ingestion skips identical source bytes. Changed versions require a distinct knowledge date. The SQLite history view computes exclusive end dates with LEAD. Publication and effective dates must be on or before the requested date. Knowledge intervals are half-open. Ranking precedes withdrawal and conflict exclusion. Versions replace the complete direction. A recursive CTE follows predecessors.
- backend/research.py resolves intent and dates, filters eligible documents, ranks paragraphs, aligns historical versions by family and paragraph, assembles an extractive answer and verifies each claim. The local vector provider projects normalized terms onto a topic vocabulary. A persistent SQLite cache stores document vectors. Ranking combines lexical overlap, title and body matches and cosine similarity. Only one family wins. Exact quote checks protect numbers and identifiers. Relevance and unsupported-premise detection remain heuristic.
- The graph and document browser expose historical records, including withdrawn versions. Only the answer pipeline determines applicability. The side-by-side view highlights positional word differences. The timeline uses the latest turn's date and knowledge cutoff.

## Optional adapters

Keep NIYAM_LIVE unset. NIYAM_DATA selects the SQLite directory and defaults to .state. HOST and PORT control the server. Install requirements-agent.txt and set NIYAM_ADK=1 to run the six deterministic stages through Google ADK locally. The default Python pipeline runs the same functions directly.

NIYAM_LIVE=1 opts into external Gemini generation and embeddings. It requires GEMINI_API_KEY, GEMINI_MODEL and GEMINI_EMBEDDING_MODEL injected at runtime through a secret manager. It sends question text and fictional evidence externally and may incur charges. Leave it off without explicit approval. Generated claims must match the ordered extractive answer exactly or the system abstains. The offline evaluation dashboard always evaluates the local provider.

For a manually verified public RBI source, run the following only with authorized public downloads. Supply reviewed publication and effective dates. The operator CLI accepts direct HTTPS on allowlisted RBI hosts, rejects redirects, limits downloads to 10 MB and stores imports separately. Check the original for accuracy. PDF extraction is line-based and requires selectable text. HTML paragraphs are extracted without executing scripts. Imported material is excluded from answers, vectorization and warehouse exports.

```sh
python -m backend.rbi "$RBI_DIRECT_URL" "$REVIEWED_TITLE" "$PUBLISHED" "$EFFECTIVE"
```

## Quality gates and data engineering

```sh
pip install -r requirements-agent.txt playwright
python -m unittest discover -v
python workflow.py
python -m backend.warehouse
# With the offline server running in a second shell
python -m playwright install chromium
python tests/browser.py
```

The browser test refreshes the screenshots under docs. GitHub Actions is manually triggered to avoid unapproved private runner usage.

Use a separate Python environment for Airflow. Install requirements.txt and requirements-airflow.txt there. In an isolated workspace run the following from the repository root.

```sh
export AIRFLOW_HOME="$PWD/.state/airflow" AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
export PYTHONPATH="$PWD" NIYAM_DATA="$PWD/.state/airdata"
export AIRFLOW__DATABASE__SQL_ALCHEMY_POOL_ENABLED=False
airflow db migrate
airflow dags test niyam_documents 2026-02-01
```

The daily DAG indexes documents, gates on the curated cases and atomically stages versions.ndjson. Use one shared local data directory for its tasks. For a separately approved BigQuery environment, review gcp/versions.sql, create the staging table, load the NDJSON with explicit schema and WRITE_TRUNCATE, then run the merge and view definitions. The table function resolves both clocks. The recursive view traces ancestry. No automatic cloud load runs. The optional dataset in gcp/versions.tf defaults off. The existing Cloud Run template would still create a service if applied. Do not apply it to this local server.

[Historical v0.6 notes](docs/legacy-v06.md) describe the retained command-line and demo entry points. The Dockerfile now starts the new workspace.
