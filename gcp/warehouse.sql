-- BigQuery Standard SQL; review before execution in an authorized project.
CREATE SCHEMA IF NOT EXISTS niyamgraph OPTIONS(location='US');
CREATE TABLE IF NOT EXISTS niyamgraph.documents (
  document_id STRING NOT NULL, publication_date DATE NOT NULL,
  scope STRING, title STRING, source_url STRING, source_hash STRING
) PARTITION BY publication_date CLUSTER BY scope, document_id;
CREATE TABLE IF NOT EXISTS niyamgraph.chunks (
  chunk_id STRING NOT NULL, document_id STRING NOT NULL,
  publication_date DATE NOT NULL, source_hash STRING, body STRING,
  source_mode STRING, embedding ARRAY<FLOAT64>
) PARTITION BY publication_date CLUSTER BY document_id;
CREATE TABLE IF NOT EXISTS niyamgraph.relationships (
  source_id STRING, target_id STRING, relation STRING, review_status STRING
);
-- Publication filtering is not proof of legal validity. Actual effective dates,
-- clause amendments, and reviewed supersession relationships remain separate work.
