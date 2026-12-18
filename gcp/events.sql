-- Additive v2 side table. Load events.ndjson after creating it.
CREATE TABLE IF NOT EXISTS niyamgraph.provision_events (
 id STRING, known DATE, para STRING, provision STRING, recorded DATETIME,
 seq INT64, dependency STRING, cross_ref STRING, conflict STRING
);
CREATE OR REPLACE TABLE FUNCTION niyamgraph.provisions(as_of DATE, cutoff DATETIME)
AS (
 WITH ranked AS (
 SELECT v.*, p.provision,p.recorded,p.dependency,p.cross_ref,p.conflict
 FROM niyamgraph.version_events v JOIN niyamgraph.provision_events p USING(id,known,para)
 WHERE v.effective<=as_of AND v.published<=DATE(cutoff) AND p.recorded<=cutoff
 QUALIFY ROW_NUMBER() OVER(PARTITION BY p.provision ORDER BY v.effective DESC,p.recorded DESC,p.seq DESC)=1
 ), active AS (SELECT * FROM ranked WHERE action!='Withdrawn')
 SELECT a.*, b.id AS conflicting_id, d.id AS dependency_id
 FROM active a LEFT JOIN active b ON b.conflict=a.provision
 LEFT JOIN active d ON a.dependency=d.provision
);
