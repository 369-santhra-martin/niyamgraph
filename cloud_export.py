from synthetic_regulations import database,resolve
from contextlib import closing
import json
from pathlib import Path

def export(directory):
    path=Path(directory);path.mkdir(parents=True,exist_ok=True)
    with closing(database()) as db:
        rows=[dict(r) for r in db.execute('SELECT * FROM clauses ORDER BY document_id')]
        eligible=resolve(db,'2025-05-01','2025-05-01','demo_banks')
    fields=[('document_id','STRING'),('clause_id','STRING'),('scope','STRING'),('published','DATE'),('effective','DATE'),('revision','INTEGER'),('action','STRING'),('body','STRING'),('prior_id','STRING'),('provenance','STRING')]
    expected={'eligible_count':len(eligible),'revision_sum':sum(r['revision'] for r in eligible)}
    (path/'data.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
    (path/'schema.json').write_text(json.dumps([{'name':n,'type':t,'mode':'NULLABLE'} for n,t in fields],indent=2))
    (path/'expected.json').write_text(json.dumps(expected,indent=2))
    return expected

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('directory',nargs='?',default='cloud_sample');a=p.parse_args();print(json.dumps(export(a.directory),indent=2))
