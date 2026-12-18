"""Publication-time catalog, not a legal applicability engine."""
import argparse,json,sqlite3
from datetime import date
from pathlib import Path

def create_catalog(records):
    db=sqlite3.connect(':memory:'); db.execute('PRAGMA foreign_keys=ON')
    db.executescript('CREATE TABLE documents(id TEXT PRIMARY KEY,published TEXT NOT NULL,scope TEXT NOT NULL,kind TEXT NOT NULL,title TEXT NOT NULL,url TEXT NOT NULL); CREATE TABLE edges(source TEXT REFERENCES documents(id),target TEXT REFERENCES documents(id),relation TEXT,PRIMARY KEY(source,target,relation));')
    for r in records:
        date.fromisoformat(r['published']); db.execute('INSERT INTO documents VALUES(?,?,?,?,?,?)',tuple(r[k] for k in ('id','published','scope','kind','title','url')))
    for r in records:
        for target in r.get('amends',[]): db.execute('INSERT INTO edges VALUES(?,?,?)',(r['id'],target,'amends'))
    db.commit(); db.row_factory=sqlite3.Row; return db

def timeline(db,as_of,scope=None):
    day=date.fromisoformat(as_of).isoformat()
    # Publication cutoff only. Scope is literal metadata, not legal coverage inference.
    return [dict(r) for r in db.execute('SELECT * FROM documents WHERE published<=? AND (? IS NULL OR scope=?) ORDER BY published,id',(day,scope,scope))]

def amendments(db,doc,as_of):
    day=date.fromisoformat(as_of).isoformat()
    return [dict(r) for r in db.execute('SELECT d.* FROM edges e JOIN documents d ON e.source=d.id WHERE e.target=? AND e.relation=\'amends\' AND d.published<=? ORDER BY d.published,d.id',(doc,day))]

def main():
    p=argparse.ArgumentParser(); p.add_argument('--as-of',required=True); p.add_argument('--scope'); p.add_argument('--amendments-of'); a=p.parse_args()
    with create_catalog(json.loads(Path(__file__).with_name('catalog.json').read_text())) as db:
        results=amendments(db,a.amendments_of,a.as_of) if a.amendments_of else timeline(db,a.as_of,a.scope)
    print(json.dumps({'warning':'Publication dates only; not a determination of rules in force. Seed catalog is incomplete.', 'records':results},ensure_ascii=False,indent=2))
if __name__=='__main__': main()
