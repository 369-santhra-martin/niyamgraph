-- GoogleSQL. Load versions.ndjson into version_stage using WRITE_TRUNCATE.
CREATE TABLE IF NOT EXISTS niyamgraph.version_stage (
 id STRING, family STRING, title STRING, entity STRING, published DATE,
 effective DATE, known DATE, action STRING, prior STRING, digest STRING,
 para STRING, body STRING
);
CREATE TABLE IF NOT EXISTS niyamgraph.version_events
PARTITION BY known CLUSTER BY entity,family,para
AS SELECT * FROM niyamgraph.version_stage WHERE FALSE;
ASSERT NOT EXISTS(
 SELECT 1 FROM niyamgraph.version_stage GROUP BY id,para,known HAVING COUNT(*)>1
) AS 'Duplicate version key';
MERGE niyamgraph.version_events t USING niyamgraph.version_stage s
ON t.id=s.id AND t.para=s.para AND t.known=s.known
WHEN NOT MATCHED THEN INSERT ROW;
CREATE OR REPLACE VIEW niyamgraph.clause_scd AS
WITH snapshots AS (
 SELECT DISTINCT id,known FROM niyamgraph.version_events
), intervals AS (
 SELECT *,LEAD(known) OVER(PARTITION BY id ORDER BY known) AS recorded_until FROM snapshots
)
SELECT e.*,i.recorded_until FROM niyamgraph.version_events e JOIN intervals i USING(id,known);
CREATE OR REPLACE TABLE FUNCTION niyamgraph.applicable(as_of DATE, known_by DATE)
AS (
 WITH eligible AS (
 SELECT * FROM niyamgraph.clause_scd
 WHERE family NOT IN ('DFA-PAY','DFA-REC','DFA-CLR','DFA-CHK') AND published<=as_of AND effective<=as_of AND known<=known_by
 AND (recorded_until IS NULL OR known_by<recorded_until)
 QUALIFY DENSE_RANK() OVER(PARTITION BY family ORDER BY effective DESC)=1
 ), winners AS (
 SELECT family,ANY_VALUE(id) AS id FROM eligible GROUP BY family HAVING COUNT(DISTINCT id)=1
 )
 SELECT e.* FROM eligible e JOIN winners USING(family,id) WHERE e.action!='Withdrawn'
);
CREATE OR REPLACE VIEW niyamgraph.ancestors AS
WITH RECURSIVE edges AS (
 SELECT DISTINCT id,prior FROM niyamgraph.clause_scd WHERE recorded_until IS NULL
), walk AS (
 SELECT id AS root,id,prior,[id] AS visited FROM edges
 UNION ALL
 SELECT w.root,e.id,e.prior,ARRAY_CONCAT(w.visited,[e.id])
 FROM walk w JOIN edges e ON w.prior=e.id WHERE e.id NOT IN UNNEST(w.visited)
)
SELECT root,id,ARRAY_LENGTH(visited)-1 AS depth FROM walk;
