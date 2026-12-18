"""Local-only evidence browser. Run python app.py and open http://127.0.0.1:8002."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import parse_qs,urlsplit
from html import escape
from retrieval import open_db,demo
from research_agent import research
import json
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        args=parse_qs(urlsplit(self.path).query); q=args.get('q',['CKYCR'])[0]; day=args.get('day',['2025-12-31'])[0]
        with open_db(':memory:') as db:
            demo(db)
            try: result=research(db,q,day); hits=result['evidence']; warning=result['warning']; edges=result['amendment_edges']
            except ValueError: hits=[]; edges=[]; warning='Invalid date.'
        cards=''.join(f'<article><b>{escape(h["citation_id"])} — {escape(h["title"])}</b><p>{escape(h["body"])}</p><small>{escape(h["published"])} | {escape(h["mode"])} | <a href="{escape(h["url"],quote=True)}">RBI source</a></small></article>' for h in hits) or '<p>No evidence found.</p>'
        page=f'''<!doctype html><html><meta charset="utf-8"><title>NiyamGraph</title><style>body{{font:16px system-ui;max-width:850px;margin:48px auto;padding:20px;color:#173044}}article{{border-bottom:1px solid #ddd;padding:20px 0}}input,button{{font:inherit;padding:8px;margin:4px}}small{{color:#53616c}}</style><h1>NiyamGraph</h1><p>Regulatory evidence explorer — offline summary corpus.</p><form><label>Question <input name="q" value="{escape(q,quote=True)}"></label><label>Published by <input type="date" name="day" value="{escape(day,quote=True)}"></label><button>Search</button></form><p>{escape(warning)}</p>{cards}<h2>Known amendment relationships</h2><pre style="white-space:pre-wrap">{escape(json.dumps(edges,indent=2,ensure_ascii=False))}</pre></html>'''
        self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(page.encode())
if __name__=='__main__': HTTPServer(('127.0.0.1',8002),Handler).serve_forever()
