"""Optional Gemini text embeddings + rank fusion. Never invoked by default.
Only fictional data is sent. Cache is model- and content-keyed. Model API is untested live.
"""
import hashlib,json,math,os,re,sqlite3,argparse
from contextlib import closing
from urllib.request import Request,urlopen
from synthetic_regulations import database,resolve,rank,SCOPES

def vector(v):
    if not isinstance(v,list) or not v or any(type(x) not in (int,float) or not math.isfinite(x) for x in v):raise ValueError('invalid embedding')
    norm=math.hypot(*v)
    if not norm or not math.isfinite(norm):raise ValueError('invalid norm')
    return [x/norm for x in v]

def fetch(text,kind,model,key):
    if not re.fullmatch(r'[a-zA-Z0-9.-]+',model):raise ValueError('invalid model name')
    # Embedding 001 supports taskType; other models use a textual task prefix.
    data={'content':{'parts':[{'text':text if model=='gemini-embedding-001' else f'{kind}: {text}'}]}}
    if model=='gemini-embedding-001':data['taskType']=kind
    req=Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent',data=json.dumps(data).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key})
    with urlopen(req,timeout=30) as r: return json.load(r)['embedding']['values']

class Cache:
    def __init__(self,db,model,key,provider=fetch):
        self.db,self.model,self.key,self.provider=db,model,key,provider
        db.execute('CREATE TABLE IF NOT EXISTS embedding_cache(cache_key TEXT PRIMARY KEY,values_json TEXT NOT NULL)')
    def get(self,text,kind):
        k=hashlib.sha256(json.dumps([self.model,kind,text]).encode()).hexdigest()
        r=self.db.execute('SELECT values_json FROM embedding_cache WHERE cache_key=?',(k,)).fetchone()
        if r:return vector(json.loads(r[0]))
        v=vector(self.provider(text,kind,self.model,self.key));
        with self.db:self.db.execute('INSERT OR REPLACE INTO embedding_cache VALUES(?,?)',(k,json.dumps(v)))
        return v

def hybrid(db,cache,question,as_of,known_at,scope,limit=3,min_cosine=.35):
    if not question.strip() or len(question)>500:raise ValueError('invalid question')
    rows=resolve(db,as_of,known_at,scope)
    if not rows:return []
    q=cache.get(question,'RETRIEVAL_QUERY'); lexical=rank(rows,question,len(rows)); semantic=[]
    for r in rows:
        v=cache.get(r['body'],'RETRIEVAL_DOCUMENT')
        if len(q)!=len(v):raise ValueError('embedding dimension mismatch')
        score=sum(a*b for a,b in zip(q,v))
        if score>=min_cosine:semantic.append((r['document_id'],score))
    semantic.sort(key=lambda x:(-x[1],x[0]));scores={}
    for ordering in ([x['document_id'] for x in lexical],[x[0] for x in semantic]):
        for i,k in enumerate(ordering,1):scores[k]=scores.get(k,0)+1/(60+i)
    index={r['document_id']:r for r in rows}
    return [{**index[k],'rrf_score':scores[k],'citation_id':f'DEMO-E{i}'} for i,k in enumerate(sorted(scores,key=lambda k:(-scores[k],k))[:limit],1)]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true',required=True);p.add_argument('--question',default='identity verification');p.add_argument('--as-of',default='2025-05-01');p.add_argument('--known-at',default='2025-05-01');p.add_argument('--scope',choices=SCOPES,default=SCOPES[0]);p.add_argument('--cache',default='embedding_cache.db');a=p.parse_args()
    key=os.getenv('GEMINI_API_KEY');model=os.getenv('GEMINI_EMBEDDING_MODEL')
    if not key or not model:p.error('Configure eligible free-tier GEMINI_API_KEY and GEMINI_EMBEDDING_MODEL locally')
    with closing(database()) as db,closing(sqlite3.connect(a.cache)) as c: print(json.dumps({'provenance':'synthetic','evidence':hybrid(db,Cache(c,model,key),a.question,a.as_of,a.known_at,a.scope)},indent=2))
