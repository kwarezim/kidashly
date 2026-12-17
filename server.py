#!/usr/bin/env python3
import base64, json, re, os, uuid, hashlib, webbrowser, threading, urllib.request, urllib.parse
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from enhancements import Icons, parse_bookmarks, local_image, data_image, fetch, svg_clean
ROOT=Path(__file__).resolve().parent
PORT=8765
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('port', nargs='?', type=int, default=PORT)
 PORT=parser.parse_args().port
 if not 1 <= PORT <= 65535:
  parser.error('Le port doit être compris entre 1 et 65535.')
folder='KiDashly' if PORT==8765 else f'KiDashly-test-{PORT}'
DATA=Path(os.environ.get('KIDASHLY_HOME',str(Path.home()/'Documents'/folder))).expanduser(); DATA.mkdir(parents=True,exist_ok=True)
CAT=DATA/'categories'; CAT.mkdir(exist_ok=True)
ICONS=Icons(DATA/'icons')
LOCK=threading.RLock()
def live_version(b): return hashlib.sha256(b).hexdigest()
def live_page():
 p=DATA/'live.html'
 if not p.exists(): return None
 return p.read_bytes()
def live_render(b):
 version=live_version(b)
 script="<script>setInterval(async()=>{try{const r=await fetch('/api/live-version');if(r.ok&&(await r.json()).version!=='"+version+"')location.reload()}catch(e){}},3000)</script>"
 return b.replace(b'</body>',script.encode()+b'</body>',1)
def atomic(p,s):
 t=p.with_suffix(p.suffix+'.tmp'); t.write_text(s,encoding='utf-8'); t.replace(p)
def esc(s): return str(s).replace('\\','\\\\').replace('[','\\[').replace(']','\\]').replace('\n',' ')
def unesc(s): return re.sub(r'\\(.)',r'\1',s)
IMAGES=DATA/'images'
IMAGE_EXT={'png':'png','jpeg':'jpg','gif':'gif','webp':'webp','svg+xml':'svg','x-icon':'ico'}

def store_picture(src):
 header,encoded=local_image(src).split(',',1)
 ext=IMAGE_EXT[header.split('/')[1].split(';')[0]]
 raw=base64.b64decode(encoded)
 IMAGES.mkdir(exist_ok=True)
 path=IMAGES/(hashlib.sha256(raw).hexdigest()+'.'+ext)
 if not path.exists():
  tmp=path.with_suffix('.tmp')
  tmp.write_bytes(raw)
  tmp.replace(path)
 return path.name

def read_picture(name):
 if not re.fullmatch(r'[0-9a-f]{64}\.(png|jpg|gif|webp|svg|ico)',name):
  raise ValueError('Nom de fichier image invalide')
 path=IMAGES/name
 if path.is_symlink() or not path.is_file():
  raise ValueError('Image manquante ou invalide : '+name)
 return data_image(path.read_bytes(),'image/svg+xml' if path.suffix=='.svg' else '')

def save(d):
 keep=set()
 for c in d['categories']:
  key=c['id']; assert re.fullmatch(r'[a-zA-Z0-9-]+',key)
  p=CAT/(key+'.md'); keep.add(p)
  meta={k:v for k,v in c.items() if k not in ('links','name')}
  if meta.get('image'):
   meta['images']=[meta.pop('image')]
  if meta.get('images'):
   meta['images']=[store_picture(src) for src in meta['images']]
  lines=['---',json.dumps(meta,ensure_ascii=False),'---','# '+c['name'].replace('\n',' '),'']
  for l in c['links']:
   m={k:v for k,v in l.items() if k not in ('name','url')}
   # JSON is encoded as a Markdown HTML comment, with no literal double hyphen.
   j=json.dumps(m,ensure_ascii=False).replace('--','\\u002d\\u002d')
   lines.append('- ['+esc(l['name'])+'](<'+l['url'].replace('>','%3E').replace('\n','')+'>) <!-- '+j+' -->')
  atomic(p,'\n'.join(lines)+'\n')
 for p in CAT.glob('*.md'):
  if p not in keep: p.unlink()
 atomic(DATA/'configuration.md','---\n'+json.dumps({k:v for k,v in d.items() if k!='categories'},ensure_ascii=False)+'\n---\n# Configuration de la page\n')
def load():
 p=DATA/'configuration.md'
 if not p.exists(): return None
 d=json.loads(p.read_text(encoding='utf-8').splitlines()[1]); d['categories']=[]
 for p in sorted(CAT.glob('*.md')):
  lines=p.read_text(encoding='utf-8').splitlines(); c=json.loads(lines[1]); c['name']=lines[3][2:]; c['links']=[]
  if c.get('image'):
   c['images']=[c.pop('image')]
  elif c.get('images'):
   c['images']=[read_picture(name) for name in c['images']]
  for line in lines[4:]:
   if not line.startswith('- '): continue
   m=re.fullmatch(r'- \[((?:\\.|[^\\\]])*)\]\(<([^>]*)>\)(?: <!-- (.*?) -->)?',line)
   if not m: raise ValueError(f'Ligne Markdown non reconnue dans {p.name}: {line[:100]}')
   l=json.loads(m[3]) if m[3] else {}; l.update(name=unesc(m[1]),url=m[2]); l.setdefault('id',str(uuid.uuid4())); c['links'].append(l)
  d['categories'].append(c)
 return d
class H(BaseHTTPRequestHandler):
 def out(self,b,typ='application/json',status=200):
  if isinstance(b,str): b=b.encode()
  self.send_response(status); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: http: https:; connect-src 'self'; base-uri 'none'; form-action 'none'"); self.end_headers(); self.wfile.write(b)
 def js(self,obj,status=200): self.out(json.dumps(obj,ensure_ascii=False),status=status)
 def do_GET(self):
  try:
   u=urllib.parse.urlsplit(self.path)
   if u.path=='/api/health': return self.js({'app':'KiDashly','version':7,'release':'1.1'})
   if u.path=='/': return self.out((ROOT/'editor.html').read_bytes(),'text/html; charset=utf-8')
   if u.path=='/api/data':
    with LOCK: return self.js({'data':load(),'folder':str(DATA),'published':live_page() is not None})
   if u.path in ('/live','/live/'):
    b=live_page()
    if b is None: return self.out('<!doctype html><meta charset=utf-8><title>KiDashly</title><p>Aucune publication. Enregistrez vos favoris dans l’éditeur.</p><script>setTimeout(()=>location.reload(),3000)</script>','text/html; charset=utf-8')
    return self.out(live_render(b),'text/html; charset=utf-8')
   if u.path=='/api/live-version':
    b=live_page(); return self.js({'version':live_version(b) if b is not None else None})
   if u.path=='/home.html': return self.out((DATA/'home.html').read_bytes(),'text/html; charset=utf-8')
   if u.path=='/api/icons':
    q=urllib.parse.parse_qs(u.query); return self.js(ICONS.search(q.get('q',[''])[0],q.get('prefix',[''])[0]))
   if u.path=='/api/collections': return self.js({'prefixes':ICONS.collections()})
   if u.path=='/api/icon':
    name=urllib.parse.parse_qs(u.query).get('name',[''])[0]; return self.out(ICONS.get(name),'image/svg+xml')
   self.js({'error':'Introuvable'},404)
  except Exception as e: self.js({'error':str(e)},500)
 def do_POST(self):
  try:
   if self.headers.get('Origin') not in (f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'): return self.js({'error':'Origine refusée'},403)
   n=int(self.headers.get('Content-Length',0)); assert 0<n<100_000_000
   d=json.loads(self.rfile.read(n))
   if self.path=='/api/import': return self.js(parse_bookmarks(d['html']))
   if self.path=='/api/download-collection': return self.js(ICONS.download(d['prefix']))
   if self.path=='/api/collection': return self.js(ICONS.install(d))
   if self.path=='/api/image':
    src=d['src']
    if src.startswith('data:image/'): result=local_image(src)
    elif src.lstrip().startswith('<svg'): result=data_image(svg_clean(src.encode()),'image/svg+xml')
    elif urllib.parse.urlsplit(src).scheme in ('http','https'): result=data_image(*fetch(src))
    else: raise ValueError('Source image invalide')
    return self.js({'image':result})
   if self.path=='/api/save':
    with LOCK:
     if 'data' in d and 'html' in d:
      if not isinstance(d['html'],str) or not d['html'].startswith('<!doctype html>'): raise ValueError('HTML de publication invalide')
      save(d['data']); atomic(DATA/'live.html',d['html'])
     else: save(d)
    return self.js({'ok':True})
   if self.path=='/api/export': atomic(DATA/'home.html',d['html']); return self.js({'path':str(DATA/'home.html'),'url':(DATA/'home.html').as_uri()})
   self.js({'error':'Introuvable'},404)
  except Exception as e: self.js({'error':str(e)},500)
if __name__=='__main__':
 server=ThreadingHTTPServer(('127.0.0.1',PORT),H)
 url=f'http://127.0.0.1:{PORT}'
 print('Éditeur : '+url+'\nLecture seule : '+url+'/live\nDonnées : '+str(DATA),flush=True)
 if not os.environ.get('KIDASHLY_NO_BROWSER'): threading.Timer(.5,lambda:webbrowser.open(url)).start()
 server.serve_forever()
