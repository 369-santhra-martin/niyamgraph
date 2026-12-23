# NiyamGraph

A local research workspace for exploring how fictional financial directions change over time. The Demo Financial Authority is fictional. The separate RBI archive requires human review. Never use this system to determine real obligations.

## Dashboard previews

**Research workspace** — temporal document retrieval, evidence and citation review.

[![NiyamGraph research workspace](docs/research.png)](docs/research.png)

| Historical version comparison | Knowledge graph |
| --- | --- |
| [![Historical version comparison showing changes between fictional regulatory provisions](docs/comparison.png)](docs/comparison.png) | [![Interactive knowledge graph showing provision relationships](docs/graph.png)](docs/graph.png) |

*Click any screenshot to view it at full resolution. The screenshots use the fictional demo corpus.*

[Source viewer](docs/source.png) · [Evaluation dashboard](docs/evaluation.png) · [Mobile layout](docs/mobile.png) · [All screens](docs/screens.md) · [Architecture and data model](docs/architecture.md) · [Validation and open work](DEVELOPMENT_STATUS.md)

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
- backend/store.py deterministically emits 12 topics × 4 entities × 4 releases. backend/provisions.py adds 12 fictional instruments with 14 provision events. The standard database has 204 instruments and 386 paragraphs. Each release has stable paragraph numbers or a withdrawal notice. SHA-256 keys preserve originals. Ingestion skips identical source bytes. Changed versions require a distinct knowledge date. The SQLite history view computes exclusive end dates with LEAD. Publication and effective dates must be on or before the requested date. Knowledge intervals are half-open. Ranking precedes withdrawal and conflict exclusion. The original 192 instruments replace whole directions. The additional ledger resolves each stable provision independently, including retrospectivity and same-day corrections. A recursive CTE follows predecessors.
- backend/research.py resolves intent and dates, filters eligible documents, ranks paragraphs, aligns historical versions by family and paragraph, assembles an extractive answer and verifies each claim. A supervised NumPy network trains from the fictional topic descriptions and short training phrases on first use. Set NIYAM_ENCODER=concept for deterministic topic projections. A persistent SQLite cache stores document vectors. Ranking combines lexical overlap, title and body matches and cosine similarity. The query planner splits up to four topics. Each legacy topic selects one family. The event ledger uses deterministic provision matching and dependency expansion. Exact quote checks protect numbers and identifiers. Relevance and unsupported-premise detection remain heuristic.
- The graph and document browser expose historical records, including withdrawn versions. Only the answer pipeline determines applicability. Compare aligns stable provisions and highlights word additions, deletions, modifications and renumbering. Use Changes only to hide unchanged rows. The timeline follows the leading result of the latest turn. Open Knowledge date to edit the time cutoff. The graph shows historical links, including withdrawn documents.

## Reconstruct a decision

Select Banks. Ask “Instant transfer deadline” as of 10 January 2025, with knowledge on 10 February 2025 at 15:29 and again at 15:30. The cited deadline changes from four hours to three. Set both dates to 15 July 2025 to see the unresolved conflict. Ask “Settlement logs” to follow the reconciliation dependency. See [the model and time rules](docs/architecture.md).

For authorized manual imports use `python -m backend.manual PATH TITLE YYYY-MM-DD YYYY-MM-DD` with publication and effective dates in that order. Local HTML and PDF files enter the unverified Manual archive. Reload Documents to view them. Do not place private files under version control or use these records for real compliance advice.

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
python -m backend.validation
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

The daily DAG indexes documents, gates on the curated cases and validates all paragraphs against archived inputs and publishes versions.ndjson, events.ndjson and manifest.ndjson together through one atomic current symlink switch. Use one shared local data directory for its tasks. For a separately approved BigQuery environment, review gcp/versions.sql, create the staging table, load the NDJSON with explicit schema and WRITE_TRUNCATE, then run the merge and view definitions. The table function resolves both clocks. The recursive view traces ancestry. Load events.ndjson separately with overwrite semantics into the side table in gcp/events.sql. The provisions function uses this second table. No automatic cloud load runs. The optional dataset in gcp/versions.tf defaults off. The existing Cloud Run template would still create a service if applied. Do not apply it to this local server.

[Historical v0.6 notes](docs/legacy-v06.md) describe the retained command-line and demo entry points. The Dockerfile now starts the new workspace.


## Reproduce the constrained Docker build

After the frontend build above, the tested BuildKit path reuses its output. An optional CA bundle can be supplied through the BuildKit secret named ca on managed networks.

```sh
docker build --build-arg ASSETS=prebuilt --build-context prebuilt=frontend/dist -t niyamgraph:review .
docker run --rm --network none niyamgraph:review
```

Use a second shell and docker exec to inspect localhost port 8080 inside the isolated container. Allow startup to finish before checking readiness. The image omits the optional ADK package. The default Dockerfile build compiles the UI in a Node stage.

For reproducible evaluation, use a fresh NIYAM_DATA directory and leave NIYAM_LIVE unset. See [validation results](DEVELOPMENT_STATUS.md) and [recovery procedure](docs/architecture.md#isolated-recovery-drill).

## Quality controls

- At 1 June 2024, ask “Instant transfers 12 hours”, “Instant transfers 720 minutes” and “Instant transfers 12 seconds”. Only the first two match. Quantities use exact rational arithmetic. Calendar years convert to 12 months. Calendar months never convert to a fixed number of days. Percentages convert to basis points. Currencies never convert across denominations. Bare, ambiguous or unsupported numerical premises trigger abstention. See [limits](docs/architecture.md#measurement-checks).
- In Knowledge graph, choose Instant Transfer Directions, navigate the provision list with Up and Down, and open linked paragraphs with Enter. Escape closes a source and returns focus. In History and Saved research, search by question, date or source ID and toggle bookmarks.
- Evaluation separates the 16 new [adversarial cases](docs/adversarial.json) from the 30 and 10 regression prompts. All are authored synthetic examples. Reloading runs the same cases, so only their first run was fresh.
- Readers must resolve `current` once before opening multiple files. The older top-level filenames remain aliases. Use `python -m backend.warehouse --repair` only to rebuild fictional projections from intact archives. Consult the [isolated failure drill](docs/architecture.md#isolated-recovery-drill).
