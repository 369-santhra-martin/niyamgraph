# Architecture and data model

```mermaid
flowchart LR
  A[192 replacement documents] --> I[Hash and parse]
  B[12 partial instruments] --> E[Provision events]
  I --> D[(SQLite originals and clauses)]
  E --> D
  D --> R[Temporal selection]
  R --> H[Hybrid ranking or provision lookup]
  H --> V[Verify claims and conflicts]
  V --> U[React research workspace]
  D --> G[Lineage and source viewer]
  G --> U
  M[Manual and RBI archives] --> G
  D --> Q[Airflow quality checks]
  Q --> S[Two local NDJSON exports]
```

Only fictional sources enter answer generation and exports. Browser-local conversations do not enter the warehouse. The optional external model path is disabled by default.

| Relation | Key | Purpose |
|---|---|---|
| archive | SHA-256 | Original bytes |
| docs | id, known | Version metadata and predecessor |
| chunks | id, known, para | Exact citeable text |
| history | docs with LEAD | Exclusive end of the recorded interval |
| events | id, known, para | Stable provision, minute recorded, sequence and links |
| ledger | events joined to docs and chunks | Event reconstruction |
| embedding_cache | model, task and content digest | Persistent document vectors |

## Temporal semantics

The 192 whole replacements require publication and effectiveness by the requested date, with a separate knowledge interval. The event ledger allows a later publication to change an earlier effective date only once it is known. Its timestamp is a fictional local civil time with minute precision. Omitted time means 23:59. SQL ranks eligible events by effective date, recording time and sequence within each stable provision. Withdrawal removes the winning provision without resurrecting an earlier version. A same-day correction receives a distinct instrument ID. Conflicts and dependencies are explicitly authored edges. Conflict responses link both instruments and withhold a conclusion. Cross-references are navigational.

```mermaid
flowchart LR
  A[PAY-1 §3.2] -->|renumbered| B[PAY-3 §5.4]
  B -->|amended| C[PAY-7 §5.4]
  C -->|depends on| D[REC §2.1]
  E[PAY-4 §3.1] -->|corrected| F[PAY-5 §3.1]
  F <-->|July conflict| G[CLR-1 §1.1]
  G -->|withdrawn| H[CLR-2]
```

## Retrieval

The NumPy encoder learns a 32-unit tanh hidden layer and a 12-class softmax output with 180 full-batch gradient updates, seeded with 17. Training uses 72 short texts from topic titles, templates and three alternate phrases per class. At inference the normalized bag of vocabulary terms passes through the trained hidden layer. A small constant avoids zero-length vectors. Only vocabulary-backed plural and suffix variants are accepted. A changed encoder requires a new cache namespace. The model test checks weight movement, the actual forward pass and distinct outputs.

This small classifier cannot infer legal meaning, negation or arbitrary paraphrases reliably. The neural representation supplements lexical scoring. Rule-based matching handles the provision ledger. Questions are split heuristically and the answer is extractive. Verification checks source text, identifier, entity, dates and numerical premises. Confidence labels describe matching or abstention, not a calibrated probability. The graph represents relationships at issuance. Side-by-side diffs compare document text by paragraph number and word position, so use the graph to follow renumbering.

## Isolated recovery drill

Use the separate Airflow environment and variables in README. The following sequence creates a disposable synthetic database. Use unused logical dates for repeated DAG tests. Check the failed task log for “Incomplete projection” before accepting the expected failure.

```sh
export NIYAM_DATA="$(mktemp -d)"
airflow dags test niyam_documents 2026-03-01
airflow dags test niyam_documents 2026-04-01
sha256sum "$NIYAM_DATA"/*.ndjson > "$NIYAM_DATA/checksums"
python - <<'PY'
from backend.store import connect
db = connect()
assert db.execute("DELETE FROM chunks WHERE id='DFA-PAY-2'").rowcount == 1
db.commit()
PY
if airflow dags test niyam_documents 2026-05-01; then exit 1; fi
sha256sum -c "$NIYAM_DATA/checksums"
python -c 'from backend.store import connect; from backend.provisions import load; load(connect(), reprocess=True)'
airflow dags test niyam_documents 2026-06-01
sha256sum -c "$NIYAM_DATA/checksums"
```

The ledger replay restores projections from deterministic instrument records after checking the stored document digest. Two exports are replaced individually. A crash between replacements can require rerunning publication. SQLite queries are the offline SQL alternative. The BigQuery scripts are review artifacts. Never apply infrastructure as part of this drill.
