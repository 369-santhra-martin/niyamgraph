# Development status

Offline review build on feat/temporal-workbench, draft PR 1. The service is private, single-user and intended for fictional research. No live API calls, infrastructure changes or hosted workflows were used for this update.

[Architecture and recovery](docs/architecture.md) · [Chromium captures](docs/screens.md) · [Attribution audit](docs/identity.md)

## Observed validation

- Python 3.12 passed 83 tests, retaining all 70 baseline tests. The original workflow passed 80/80 including 16 withdrawals. The original dashboard regression passed 10/10. The optional ADK test ran the local six-stage pipeline. SequentialAgent has a deprecation warning.
- The 192 original documents plus 12 instruments produced 204 documents, 386 paragraphs and 14 provision events. Airflow 3.4.1 added 12 records to the previous database and zero on replay. Removing the isolated PAY-2 paragraph failed the publication gate. Reprocessing restored both export checksums and the recovery DAG succeeded with zero additions. The first build's SQLite pooling issue was avoided by disabling pooling.
- Chromium traversed all eight pages on desktop and mobile, checked 390-pixel overflow and exercised citation highlighting, PDF decode, comparison, saved session restore, historical follow-up, graph zoom and filtering, keyboard activation, Escape and focus return. This is targeted coverage rather than a full accessibility audit.
- The React build passed type checking. The non-root Docker runtime used the prebuilt frontend with networking disabled. It served HTTP 200, listed 204 documents and 386 chunks and answered grievance and transfer queries. An initial two-second readiness wait was too short. Eight seconds worked. The default Node stage was not rebuilt in this final check.
- Terraform 1.11.4 validated the unchanged configuration after backend-disabled initialization. SQLGlot parsed the BigQuery event script and the versions script with the unsupported ASSERT statement expressed as a SELECT for the parser. BigQuery execution and cloud loading remain unverified.

## Evaluation record

| Run | Passed | Precision | Recall | Temporal | Required abstention | Exact citations |
|---|---:|---:|---:|---:|---:|---:|
| [First challenge](docs/heldout-initial.json) | 26/30 | 83.3% | 95.2% | 100% | 80% | 100% |
| [First fixes](docs/heldout.json) | 29/30 | 100% | 95.2% | 100% | 100% | 100% |
| [Vocabulary rerun](docs/evaluation-latest.json) | 30/30 | 100% | 100% | 100% | 100% | 100% |
| [Fresh cases](docs/evaluation-latest.json) | 12/12 | 100% | 100% | 100% | 100% | 100% |

The first failures involved fees, lender scope, location and grievance resolution. The encoder discarded the unfamiliar noun “resolution”. Vocabulary-constrained word forms now map it to the learned verb. The 30 cases became regression data after inspection. Twelve new cases were reserved for the subsequent run. Latest observed median and mean latencies were 1.16 and 3.98 ms on the rerun, 1.00 and 1.13 ms on fresh cases. These measure local answer calls with a cache, excluding HTTP and rendering.

Precision and recall count the leading paragraph per returned document. Exact citation accuracy checks all emitted text against the source, not relevance or legal entailment. Temporal accuracy covers labeled boundary, knowledge, conflict and partial cases. Abstention measures refusal on expected negatives. These small synthetic sets share the product domain and do not establish general accuracy.

## Scope and remaining work

The local model performs genuine inference over a narrow synthetic vocabulary. It is not a pretrained general language model. Gemini generation and external embeddings remain mock-tested. Live RBI access previously returned HTTP 403. No retry or bypass was attempted in this update. Authorized manual imports remain separate, unverified and excluded from answers. OCR and real regulatory interpretation need independent validation.

The new event rules cover authored relationships and minute-level corrections within the fictional transfer examples. Arbitrary legal conflict detection and automatic renumbering extraction are out of scope for this implementation. Before any shared use, add authentication, tenant isolation, audited retention, stronger document sandboxing and independent evaluation. No production deployment is authorized.
