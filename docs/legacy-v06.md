# NiyamGraph v0.6 — local prototype

Goal: point-in-time regulatory research on RBI publications. Current implementation is a free SQLite FTS5 evidence browser, not an AI compliance advisor or current-law determination.

## Run (Python 3.10+, SQLite with FTS5)
```
python -m unittest discover -v
python retrieval.py demo
python retrieval.py search CKYCR --as-of 2025-12-31
python app.py
```
Browse http://127.0.0.1:8002. The UI uses three short paraphrased research summaries, not original RBI documents. CLI uses persistent niyam.db. The five-entry seed catalog and its one amendment edge are incomplete. The UI filters publication dates; it does not determine which law was in force. Multiple source versions can appear; no official paragraph IDs are extracted yet. No generated legal answers.

## Import actual documents
```
python retrieval.py fetch bank-kyc-2025-12-29 amendment.html
python retrieval.py ingest bank-kyc-2025-12-29 amendment.html
```
The runtime cannot reach external hosts; download separately if necessary. TXT and HTML supported; PDF requires `pip install pypdf`. Verify that downloaded HTML contains the actual document rather than a challenge page. HTML extraction is basic and may include navigation. The file hash is captured and records are deduplicated. The date in the catalog must be reviewed for each document. Do not mistake ingestion time or publication date for effective date. Official sources for seed summaries: https://rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx?Id=12866 ; https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12893&Mode=0 ; https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13242&Mode=0 . The corpus is intentionally historical; subsequent amendments are not included.

## AI and cloud
`gemini.generate(task,evidence)` is an optional Gemini Developer API adapter, not connected to the UI. Set GEMINI_API_KEY and GEMINI_MODEL only when desired; mock tests only. Never commit keys. GCP warehouse DDL in `gcp/warehouse.sql` is unexecuted. CI configuration is provided but not run on GitHub. No billable services provisioned.

Next: acquire official versioned document corpus; parse clause numbers/effective dates and verify graph edges; build embeddings and hybrid retrieval, ADK agent, source verification, held-out evals, cloud integration, security tests and monitoring. Do not claim these are implemented.

## v0.3 — evidence and amendment graph tools

Run `python research_agent.py "CKYCR" --as-of 2025-12-31 --demo --db demo.db` for a read-only evidence bundle with citation IDs. Amendment traversal filters documents by publication date and bounds traversal depth, avoiding repeated visits. The demo corpus consists of summaries, not official document text; publication cutoff is not legal validity. The graph contains only catalogued relationships, not automatically extracted or complete legal amendments.

Use `python retrieval.py --db demo.db ingest DOC_ID FILE` to import downloaded RBI text or HTML (PDF extraction requires pypdf). Then use `python research_agent.py "QUESTION" --as-of YYYY-MM-DD --db demo.db`. Optional `--ai` passes only user-imported text to the Gemini adapter and declines to generate from summaries; imported provenance still needs manual verification. Model output is unverified, and citation identifiers do not prove factual support. The browser demo displays evidence and known amendment links. No ADK, embeddings, verified live model calls or cloud deployment yet.

## v0.4 — Isolated fictional regulatory corpus and temporal search

No credentials, cloud or third-party dependencies needed for this demo.

```sh
python -m unittest discover -v
python synthetic_regulations.py --benchmark
python synthetic_regulations.py --question 'identity verification' --as-of 2025-05-01 --known-at 2025-02-01
python synthetic_regulations.py --export
python demo_ui.py # http://127.0.0.1:8002 (stop app.py first if running)
```

The fictional Demo Financial Authority is NOT RBI. Its 48 clause versions are generated from eight topics, two fictional entity scopes and three revisions. The separate in-memory corpus is not inserted into RBI document tables. Effective date and publication cutoff are independent. SQL selects the latest eligible version before excluding withdrawals. Hybrid search combines token overlap and sparse TF-IDF cosine similarity; this is not neural semantic retrieval. The synthetic evaluation is generator-authored, not external ground truth or an LLM evaluation. See `synthetic_benchmark.json` and `fictional_corpus.json`. The fictional model supports replacement and withdrawal of whole demo clauses; real partial amendments require additional modeling and source review.

Optional `--ai` calls the existing Gemini adapter only if GEMINI_API_KEY and GEMINI_MODEL are set; costs/quotas depend on the account. Live Gemini generation, citation verification, ADK, and managed GCP execution are not yet validated. `gcp/fictional_temporal.sql` is an unexecuted BigQuery draft. Existing v0.3 RBI-summary UI remains available via `app.py`.

## v0.5 — tool-based investigation and deployment preparation

- `python adk_agent.py` runs read-only tools offline and emits a JSON trace; it is not an LLM. `python workflow.py` runs a reproducible quality gate. `python -m unittest discover -v` runs regression tests.
- Optional Google ADK: install `requirements-agent.txt` in a separate virtual environment, configure `GOOGLE_API_KEY` and `GEMINI_MODEL` for an eligible Developer API model, then run `python adk_agent.py --live`. No credentials are bundled. Live output remains unverified; do not run against a paid account without reviewing costs.
- Optional Airflow 3: install with official version-specific constraints in a separate environment. Put this repository on PYTHONPATH and configure Airflow's DAG folder to `dags/`. Manually trigger the quality DAG. The Python tasks are tested locally; actual Airflow runtime is not.
- Dockerfile packages the offline browser UI, not the live agent. `docker build -t portfolio-demo .` then `docker run --rm -p 8080:8080 portfolio-demo`. Terraform in `gcp/cloud_run.tf` is an optional private Cloud Run service template; supply a prebuilt image, project, region and existing least-privilege service account. No public IAM grant; scale to zero and max one instance are not cost caps. Review `terraform plan` and billing before applying; destroy after testing. No cloud resources have been provisioned.
- Framework integrations and container/Terraform deployment are not runtime-verified in this environment. Synthetic data only; prior local benchmark results are not independent model quality metrics.

## v0.6 — Local validation and external integration handoff

`python grounded_answer.py` returns exact excerpts from eligible fictional clauses; optional `--live` verifies model-selected quotes and IDs before rendering. `python embeddings.py --live` optionally requests Gemini embeddings and fuses lexical and vector ranks with a persistent content-hash cache. Its provider is mock-tested, not live. Exact quotes do not establish semantic relevance or legal validity.

Run `python demo_ui.py` for the updated offline interface, `python -m unittest discover -v` for regression tests and `python cloud_export.py` for the BigQuery sandbox input. See `gcp/SANDBOX.md` for no-billing smoke-test instructions. Framework runtimes and cloud authentication remain unverified; no resources provisioned. See `validation.txt` for actual test logs.
