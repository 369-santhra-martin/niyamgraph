WITH ranked AS (
 SELECT *, ROW_NUMBER() OVER(PARTITION BY clause_id ORDER BY effective DESC,revision DESC) AS rn
 FROM `niyamgraph_demo.clauses`
 WHERE scope='demo_banks' AND provenance='synthetic'
 AND effective<=DATE '2025-05-01' AND published<=DATE '2025-05-01'
)
SELECT COUNT(*) AS eligible_count, SUM(revision) AS revision_sum
FROM ranked WHERE rn=1 AND action='replace';
