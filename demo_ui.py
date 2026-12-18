"""Local v0.4 fictional regulatory explorer, isolated from RBI corpus."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import parse_qs,urlsplit
from html import escape
from contextlib import closing
from synthetic_regulations import database,research,SCOPES
from grounded_answer import answer
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        a=parse_qs(urlsplit(self.path).query); q=a.get('q',['identity verification'])[0][:500]; day=a.get('day',['2025-05-01'])[0]; known=a.get('known',['2025-05-01'])[0]; scope=a.get('scope',[SCOPES[0]])[0]
        try:
            with closing(database()) as db: out=research(db,q,day,known,scope)
            verified=answer(q,day,known,scope); excerpts=''.join(f'<li>{escape(x["quote"])} [{escape(x["citation_id"])}]</li>' for x in verified['claims']); grounded=f'<article><b>{escape(verified["status"])}</b><ul>{excerpts}</ul><small>Exact evidence excerpts; not generated legal advice.</small></article>'
            cards=''.join(f'<article><b>{escape(x["citation_id"])} · {escape(x["document_id"])}</b><p>{escape(x["body"])}</p><small>Published {x["published"]} · Effective {x["effective"]} · Revision {x["revision"]} · Score {x["score"]}</small></article>' for x in out['evidence']) or '<p>No matching eligible evidence.</p>'
        except ValueError:cards='<p>Invalid date, scope or question.</p>';grounded='' 
        opts=''.join(f'<option {"selected" if x==scope else ""}>{x}</option>' for x in SCOPES)
        page=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NiyamGraph | Fictional corpus</title><style>body{{font:16px system-ui;background:#f5f7fa;color:#173044;max-width:850px;margin:40px auto;padding:20px}}article{{background:white;border:1px solid #dce4ed;border-radius:10px;padding:18px;margin:12px 0}}input,select,button{{font:inherit;padding:8px;margin:4px}}small{{color:#52677a}}label{{display:inline-block}}</style><h1>NiyamGraph</h1><p><strong>FICTIONAL Demo Financial Authority — not RBI rules or legal advice.</strong></p><form><label>Question <input name="q" value="{escape(q,quote=True)}"></label><br><label>Effective as of <input type="date" name="day" value="{escape(day,quote=True)}"></label><label>Known at <input type="date" name="known" value="{escape(known,quote=True)}"></label><br><label>Scope <select name="scope">{opts}</select></label><button>Retrieve evidence</button></form><h2>Verified evidence response</h2>{grounded}<h2>Eligible evidence</h2>{cards}<p>Local lexical + sparse TF-IDF ranking. No generated legal conclusions.</p></html>'''
        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(page.encode())
if __name__=='__main__':
    import os
    HTTPServer((os.getenv('HOST','127.0.0.1'),int(os.getenv('PORT','8002'))),Handler).serve_forever()
