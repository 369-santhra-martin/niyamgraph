"""Offline document ingestion and publication-date-filtered evidence retrieval."""
import argparse,hashlib,json,re,sqlite3
from datetime import date
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import Request,urlopen
from niyam import create_catalog
ROOT=Path(__file__).parent
SCHEMA='''CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY,published TEXT NOT NULL,scope TEXT NOT NULL,kind TEXT NOT NULL,title TEXT NOT NULL,url TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS edges(source TEXT,target TEXT,relation TEXT,PRIMARY KEY(source,target,relation));
CREATE TABLE IF NOT EXISTS versions(doc_id TEXT,sha TEXT,mode TEXT,source_file TEXT,PRIMARY KEY(doc_id,sha));
CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY,doc_id TEXT,sha TEXT,paragraph INTEGER,body TEXT,mode TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(chunk_id UNINDEXED,body);'''
class TextParser(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]; self.hidden=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'): self.hidden+=1
        if tag in ('p','div','br','li','tr','h1','h2','h3'): self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style'): self.hidden=max(0,self.hidden-1)
        if tag in ('p','div','li','tr'): self.parts.append('\n')
    def handle_data(self,data):
        if not self.hidden: self.parts.append(data)
def open_db(path):
    db=sqlite3.connect(path); db.row_factory=sqlite3.Row; db.executescript(SCHEMA)
    with create_catalog(json.loads((ROOT/'catalog.json').read_text())) as seed, db:
        for table,cols in [('documents',6),('edges',3)]:
            db.executemany(f'INSERT OR IGNORE INTO {table} VALUES('+','.join('?'*cols)+')', [tuple(r) for r in seed.execute(f'SELECT * FROM {table}')])
    return db

def extract(path):
    if path.suffix.lower()=='.pdf':
        from pypdf import PdfReader
        return '\n\n'.join(p.extract_text() or '' for p in PdfReader(path).pages)
    text=path.read_text(encoding='utf-8-sig')
    if path.suffix.lower() in ('.html','.htm'):
        p=TextParser(); p.feed(text); return ''.join(p.parts)
    return text

def ingest(db,doc_id,path,mode):
    if mode not in ('user_supplied_document','source_summary','synthetic_fixture'): raise ValueError('Invalid mode')
    if not db.execute('SELECT 1 FROM documents WHERE id=?',(doc_id,)).fetchone(): raise ValueError('Document missing from catalog')
    if path.stat().st_size>25*1024*1024: raise ValueError('Oversized input')
    raw=path.read_bytes(); sha=hashlib.sha256(raw).hexdigest(); text=extract(path)
    paras=[re.sub(r'\s+',' ',x).strip() for x in text.splitlines() if x.strip()]
    chunks=[part[i:i+1800] for part in paras for i in range(0,len(part),1800)]
    if not chunks: raise ValueError('No extractable text')
    with db:
        if db.execute('SELECT 1 FROM versions WHERE doc_id=? AND sha=?',(doc_id,sha)).fetchone(): return sha
        db.execute('INSERT INTO versions VALUES(?,?,?,?)',(doc_id,sha,mode,path.name))
        for i,body in enumerate(chunks,1):
            cid=f'{doc_id}:{sha[:16]}:{i}'; db.execute('INSERT INTO chunks VALUES(?,?,?,?,?,?)',(cid,doc_id,sha,i,body,mode)); db.execute('INSERT INTO search_index VALUES(?,?)',(cid,body))
    return sha

def search(db,question,as_of,scope=None,limit=5):
    day=date.fromisoformat(as_of).isoformat(); terms=re.findall(r'[\w]+',question.lower())[:30]
    if not terms: return []
    query=' OR '.join('"'+t+'"' for t in terms)
    sql='''SELECT d.title,d.published,d.scope,d.url,c.id,c.body,c.mode,c.paragraph,c.sha FROM search_index f JOIN chunks c ON c.id=f.chunk_id JOIN documents d ON d.id=c.doc_id WHERE search_index MATCH ? AND d.published<=? AND (? IS NULL OR d.scope=?) ORDER BY bm25(search_index),d.published DESC,c.id LIMIT ?'''
    return [dict(r) for r in db.execute(sql,(query,day,scope,scope,min(max(1,limit),30)))]

def answer(db,q,day,scope=None):
    hits=search(db,q,day,scope)
    return {'question':q,'publication_cutoff':day,'status':'evidence_found' if hits else 'insufficient_evidence','evidence':hits,'warning':'Publication date only, not legal validity. Chunk numbers are extraction order, not official paragraph numbers. Summaries are not primary text. No legal advice or generated conclusion.'}
def fetch(db,doc_id,path):
    r=db.execute('SELECT url FROM documents WHERE id=?',(doc_id,)).fetchone()
    if not r: raise ValueError('Unknown document')
    with urlopen(Request(r['url'],headers={'User-Agent':'NiyamGraph research prototype/0.2'}),timeout=30) as res:
        if not res.geturl().startswith(('https://rbi.org.in/','https://www.rbi.org.in/')): raise ValueError('Unexpected redirect')
        data=res.read(25*1024*1024+1)
    if len(data)>25*1024*1024: raise ValueError('Oversized response')
    path.write_bytes(data)
def demo(db):
    for p in (ROOT/'seed_summaries').glob('*.txt'): ingest(db,p.stem,p,'source_summary')
    return answer(db,'KYC amendment CKYCR responsibility','2025-12-31','commercial banks')
def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',default='niyam.db'); s=p.add_subparsers(dest='cmd',required=True)
    i=s.add_parser('ingest'); i.add_argument('doc_id'); i.add_argument('path',type=Path)
    f=s.add_parser('fetch'); f.add_argument('doc_id'); f.add_argument('path',type=Path)
    q=s.add_parser('search'); q.add_argument('question'); q.add_argument('--as-of',required=True); q.add_argument('--scope'); s.add_parser('demo'); a=p.parse_args()
    with open_db(a.db) as db:
        if a.cmd=='fetch': fetch(db,a.doc_id,a.path); return
        if a.cmd=='ingest': out={'sha':ingest(db,a.doc_id,a.path,'user_supplied_document')}
        elif a.cmd=='demo': out=demo(db)
        else: out=answer(db,a.question,a.as_of,a.scope)
        print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
