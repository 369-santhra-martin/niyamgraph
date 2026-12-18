-- Draft BigQuery SQL, isolated from the real RBI document tables. Not cloud-tested.
CREATE TABLE IF NOT EXISTS niyamgraph.demo_clauses (
  document_id STRING, clause_id STRING, scope STRING, published DATE,
  effective DATE, revision INT64, action STRING, body STRING,
  prior_id STRING, provenance STRING
) PARTITION BY effective CLUSTER BY scope, clause_id;
-- Parameterized read-only retrieval: use DATE parameters as_of and known_at.
WITH eligible AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY clause_id ORDER BY effective DESC, revision DESC) AS rn
  FROM niyamgraph.demo_clauses
  WHERE effective <= @as_of AND published <= @known_at AND scope = @scope AND provenance = 'synthetic'
)
SELECT * EXCEPT(rn) FROM eligible WHERE rn = 1 AND action = 'replace';
