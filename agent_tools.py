"""Read-only tools for fictional regulations, never real RBI legal conclusions."""
from contextlib import closing
from synthetic_regulations import database,research,resolve,SCOPES

def make_tools(question='identity verification',as_of='2025-05-01',known_at='2025-05-01',scope=SCOPES[0]):
    if not question.strip() or len(question)>500: raise ValueError('Question length must be 1-500')
    with closing(database()) as db:
        out=research(db,question,as_of,known_at,scope)
        eligible=resolve(db,as_of,known_at,scope)
        ids={r['document_id'] for r in eligible}
        history=[dict(r) for r in db.execute('SELECT document_id,prior_id,clause_id,published,effective,action FROM clauses WHERE scope=? AND published<=? ORDER BY clause_id,revision',(scope,known_at))]
    def retrieve_evidence() -> dict:
        """Return ranked fictional evidence for the fixed question and date cutoffs."""
        from copy import deepcopy
        return deepcopy(out)
    def get_regulatory_history() -> dict:
        """Return known fictional amendments for this scope, marking eligibility."""
        return {'provenance':'synthetic','history':[dict(r,eligible=r['document_id'] in ids) for r in history]}
    def verify_citations(citation_ids: list[str]) -> dict:
        """Check citation identifiers against retrieved eligible evidence; not claim entailment."""
        allowed={r['citation_id'] for r in out['evidence']}
        invalid=sorted(set(citation_ids)-allowed)
        return {'valid':bool(citation_ids) and not invalid,'invalid':invalid,'warning':'Identifier check only, not factual or legal verification.'}
    return [retrieve_evidence,get_regulatory_history,verify_citations]

def offline_report(question='identity verification',as_of='2025-05-01',known_at='2025-05-01',scope=SCOPES[0]):
    a,b,c=make_tools(question,as_of,known_at,scope); evidence=a(); ids=[r['citation_id'] for r in evidence['evidence']]
    return {'mode':'deterministic_tools','warning':'FICTIONAL ONLY — not RBI rules or legal advice','trace':[{'tool':a.__name__,'result':evidence},{'tool':b.__name__,'result':b()},{'tool':c.__name__,'result':c(ids)}]}
