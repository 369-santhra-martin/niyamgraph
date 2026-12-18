# Development status

The offline research workspace is ready for review. Production regulatory use and live cloud integrations remain unverified. Work started at bfb22b3 on main.

## Implemented and checked locally

- React, TypeScript and Python workspace with dated conversations, local saves and search history, document archive, source highlights, original previews, version comparison, clickable ancestry and paragraph nodes, evaluation and ingestion views. Screenshots are linked in README.
- 192 fictional document releases across 48 families, 372 paragraphs, three formats and 12 withdrawals. Local SHA-256 archive, incremental ingestion, bitemporal version resolution, recursive traversal and offline topic-vector cache.
- Six research stages with optional ADK orchestration. Strict extractive generation rejects modified claims, quote text and citations. Imported RBI documents remain outside the answer corpus.
- Python 3.12 passed 70 tests including the original 51. This included a real local Google ADK 2.17.1 run, mock neural vectors and model outputs, URL restrictions, malicious source text, conflicts, date corrections, HTTP controls and all 192 effective-date boundaries.
- The original workflow passed 80/80 cases, including 64 first-result checks and 16 withdrawals. The additional ten curated questions passed 10/10. Precision and recall at rank one, dated case accuracy and exact quote support each measured 100% on this small set. One warm API run averaged 1.46 ms per question and zero model tokens. These measurements do not establish general factual accuracy. There is no independent external benchmark.
- Node 24 type check and bundle succeeded. Chromium exercised citations, PDF decoding, comparison, save and restore, historical follow-up, search, graph, refresh, evaluation and 390px layout. Docker served the index and 192-document catalog as a non-root user with networking disabled.
- Airflow 3.4.1 ran both tasks and staged 372 rows. A first successful run logged a SQLAlchemy MissingGreenlet shutdown error. A second run with SQLite pooling disabled finished cleanly and added zero duplicates. The temporary Airflow environment was removed after testing.

## Open work and decisions

1. Live RBI retrieval returned HTTP 403 for the June 2025 example. Validate direct downloads and extraction with authorized real samples. Operator-supplied metadata needs review. There is no OCR, automatic legal interpretation or same-day correction support.
2. Gemini and neural embeddings were tested through substitutes only. Live use requires separate cost and privacy authorization. The local semantic model is a topic projection. Gemini is constrained to ordered evidence or abstention. The agent follows one topic at a time and recognizes limited follow-up phrasing. Evaluate independent paraphrases and adversarial inputs before reliance. Migrate the deprecated ADK SequentialAgent before a future breaking upgrade.
3. Warehouse SQL and Terraform are review artifacts. No BigQuery load, Terraform apply, cloud deployment or paid API call occurred. Validate schema evolution and SQL against an approved sandbox. GitHub Actions is manual pending runner quota confirmation.
4. Directions use complete replacement snapshots with stable paragraph numbers. Add partial amendments, paragraph renumbering, cross-family links, more complex source layouts and reviewed conflict resolution. The graph currently covers version and paragraph relationships. Historical search includes superseded documents.
5. Keep the service private. The local server has no multi-user access control, encrypted session store or production audit trail. Client-side saves are browser-specific. Add identity, retention controls, isolated document parsing and a security review before any shared deployment.
