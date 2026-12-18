#!/usr/bin/env python3
import html
import base64, json, re, os, uuid, hashlib, webbrowser, threading, urllib.request, urllib.parse
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from google_agenda import Agenda
from rss import service as rss, scheduler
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
LOCK=threading.RLock()
INDEX=DATA/'workspaces.json'
DEFAULT_SPACES={'personal':'🏠 Personnel','work':'💼 Travail','dev':'💻 Développement',
                'ai':'🤖 Intelligence artificielle','media':'🎬 Multimédia'}

def space_index():
 names=json.loads(INDEX.read_text(encoding='utf-8')) if INDEX.exists() else DEFAULT_SPACES.copy()
 trash=names.pop('_trash',{})
 return {'spaces':names,'trash':trash}

def spaces():
 return space_index()['spaces']

def write_index(names,trash):
 atomic(INDEX,json.dumps({**names,'_trash':trash},ensure_ascii=False,indent=2))

def manage_spaces(data):
 with LOCK:
  current=space_index()
  # L’ordre compte aussi pour détecter les modifications faites dans un autre onglet.
  if any(list(current[k].items())!=list(data['before'][k].items()) for k in current):
   raise ValueError('Les espaces ont changé. Rouvre la gestion des espaces.')
  known=set(current['spaces'])|set(current['trash'])
  names,trash={},{}
  seen=set()
  for row in data['rows']:
   key,name=row['id'],row['name'].strip()
   if key not in known: raise ValueError('Espace inconnu ou en double.')
   known.remove(key)
   if not 1<=len(name)<=60: raise ValueError('Nom attendu : 1 à 60 caractères.')
   if row['deleted']:
    trash[key]=name
   else:
    if name.casefold() in seen: raise ValueError('Deux espaces portent le même nom.')
    seen.add(name.casefold())
    names[key]=name
  if known or not names: raise ValueError('Conserve au moins un espace et vérifie la liste.')
  write_index(names,trash)
  return {'spaces':names,'trash':trash}

def update_space(current, action, name):
 with LOCK:
  index=space_index()
  names=index['spaces']
  name=name.strip()
  if not 1<=len(name)<=60: raise ValueError('Nom attendu : 1 à 60 caractères.')
  key=current if action=='rename' else uuid.uuid4().hex
  if any(k!=key and v.casefold()==name.casefold() for k,v in names.items()):
   raise ValueError('Ce nom est déjà utilisé.')
  names[key]=name
  write_index(names,index['trash'])
  return {'id':key,'spaces':names}

def prefix(key):
 return '' if key=='personal' else '/w/'+key

def rss_paths():
 for key in spaces():
  if re.fullmatch('[a-z0-9-]+',key):
   yield (DATA if key=='personal' else DATA/'workspaces'/key)/'rss.sqlite3'

def with_reader(page):
 script=(ROOT/'reader.js').read_bytes()
 head,tag,tail=page.rpartition(b'</body>')
 return head+b'<script>'+script+b'</script>'+tag+tail

def live_version(b):
 return hashlib.sha256(b+json.dumps(spaces()).encode()).hexdigest()

def live_render(b,key):
 links=''.join('<a style="color:inherit;padding:7px 10px;border-radius:6px;'+
               ('background:#4169e1' if k==key else '')+'" href="'+html.escape(prefix(k),quote=True)+
               '/live">'+html.escape(name)+'</a>' for k,name in spaces().items())
 nav='<nav aria-label="Espaces" style="display:flex;flex-wrap:wrap;justify-content:center;gap:5px;padding:12px">'+links+'</nav>'
 if b is None:
  return '<!doctype html><meta charset=utf-8><title>KiDashly</title><body style="background:#10131c;color:white;text-align:center;font:14px system-ui">'+nav+'<p>Cet espace n’a pas encore été publié. Enregistre-le dans l’éditeur.</p><script>setTimeout(()=>location.reload(),5000)</script>'
 version=live_version(b)
 script="<script>setInterval(async()=>{try{const r=await fetch('"+prefix(key)+"/api/live-version');if(r.ok&&(await r.json()).version!=='"+version+"')location.reload()}catch(e){}},3000)</script>"
 return b.replace(b'<body class="view">',b'<body class="view">'+nav.encode(),1).replace(b'</body>',script.encode()+b'</body>',1)

def atomic(p,s):
 t=p.with_suffix(p.suffix+'.tmp'); t.write_text(s,encoding='utf-8'); t.replace(p)
def esc(s): return str(s).replace('\\','\\\\').replace('[','\\[').replace(']','\\]').replace('\n',' ')
def unesc(s): return re.sub(r'\\(.)',r'\1',s)
IMAGE_EXT={'png':'png','jpeg':'jpg','gif':'gif','webp':'webp','svg+xml':'svg','x-icon':'ico'}

class Workspace:
 def __init__(self,key):
  self.key=key
  self.data=DATA if key=='personal' else DATA/'workspaces'/key
  self.cat=self.data/'categories'
  self.cat.mkdir(parents=True,exist_ok=True)
  self.images=self.data/'images'
  self.icons=Icons(self.data/'icons')
  self.agenda=Agenda(self.data)

 def live_page(self):
  p=self.data/'live.html'
  if not p.exists(): return None
  return p.read_bytes()

 def store_picture(self, src):
  header,encoded=local_image(src).split(',',1)
  ext=IMAGE_EXT[header.split('/')[1].split(';')[0]]
  raw=base64.b64decode(encoded)
  self.images.mkdir(exist_ok=True)
  path=self.images/(hashlib.sha256(raw).hexdigest()+'.'+ext)
  if not path.exists():
   tmp=path.with_suffix('.tmp')
   tmp.write_bytes(raw)
   tmp.replace(path)
  return path.name

 def read_picture(self, name):
  if not re.fullmatch(r'[0-9a-f]{64}\.(png|jpg|gif|webp|svg|ico)',name):
   raise ValueError('Nom de fichier image invalide')
  path=self.images/name
  if path.is_symlink() or not path.is_file():
   raise ValueError('Image manquante ou invalide : '+name)
  return data_image(path.read_bytes(),'image/svg+xml' if path.suffix=='.svg' else '')

 def save(self, d):
  keep=set()
  for c in d['categories']:
   key=c['id']; assert re.fullmatch(r'[a-zA-Z0-9-]+',key)
   p=self.cat/(key+'.md'); keep.add(p)
   meta={k:v for k,v in c.items() if k not in ('links','name')}
   if meta.get('image'):
    meta['images']=[meta.pop('image')]
   if meta.get('images'):
    meta['images']=[self.store_picture(src) for src in meta['images']]
   lines=['---',json.dumps(meta,ensure_ascii=False),'---','# '+c['name'].replace('\n',' '),'']
   for l in c['links']:
    m={k:v for k,v in l.items() if k not in ('name','url')}
    # JSON is encoded as a Markdown HTML comment, with no literal double hyphen.
    j=json.dumps(m,ensure_ascii=False).replace('--','\\u002d\\u002d')
    lines.append('- ['+esc(l['name'])+'](<'+l['url'].replace('>','%3E').replace('\n','')+'>) <!-- '+j+' -->')
   atomic(p,'\n'.join(lines)+'\n')
  for p in self.cat.glob('*.md'):
   if p not in keep: p.unlink()
  atomic(self.data/'configuration.md','---\n'+json.dumps({k:v for k,v in d.items() if k!='categories'},ensure_ascii=False)+'\n---\n# Configuration de la page\n')
 def load(self):
  p=self.data/'configuration.md'
  if not p.exists(): return None
  d=json.loads(p.read_text(encoding='utf-8').splitlines()[1]); d['categories']=[]
  for p in sorted(self.cat.glob('*.md')):
   lines=p.read_text(encoding='utf-8').splitlines(); c=json.loads(lines[1]); c['name']=lines[3][2:]; c['links']=[]
   if c.get('image'):
    c['images']=[c.pop('image')]
   elif c.get('images'):
    c['images']=[self.read_picture(name) for name in c['images']]
   for line in lines[4:]:
    if not line.startswith('- '): continue
    m=re.fullmatch(r'- \[((?:\\.|[^\\\]])*)\]\(<([^>]*)>\)(?: <!-- (.*?) -->)?',line)
    if not m: raise ValueError(f'Ligne Markdown non reconnue dans {p.name}: {line[:100]}')
    l=json.loads(m[3]) if m[3] else {}; l.update(name=unesc(m[1]),url=m[2]); l.setdefault('id',str(uuid.uuid4())); c['links'].append(l)
   d['categories'].append(c)
  return d
 def media_files(self):
  # Seuls les fichiers créés par store_picture et Icons.get sont gérés ici.
  for folder,pattern in ((self.images,r'[0-9a-f]{64}\.(png|jpg|gif|webp|svg|ico)'),
                         (self.icons.folder,r'[a-z0-9-]+__[a-z0-9-]+\.svg')):
   if folder.is_symlink(): raise ValueError('Dossier média non autorisé')
   for path in sorted(folder.glob('*')):
    if re.fullmatch(pattern,path.name) and not path.is_symlink() and path.is_file():
     yield path

 def media_inventory(self):
  entries={}
  def register(src):
   raw=base64.b64decode(src.split(',',1)[1])
   key=hashlib.sha256(raw).hexdigest()
   return entries.setdefault(key,dict(id=key,size=len(raw),src=src,files=[],uses=[]))
  for path in self.media_files():
   src=data_image(path.read_bytes(),'image/svg+xml' if path.suffix=='.svg' else '')
   register(src)['files'].append(path.relative_to(self.data).as_posix())
  saved=self.load()
  if saved is None and any(self.cat.glob('*.md')):
   raise ValueError('Configuration manquante : impossible de vérifier les usages.')
  for c in (saved or {}).get('categories',[]):
   for i,src in enumerate(c.get('images',[])):
    register(src)['uses'].append(f"{c['name']} · image {i+1}")
   for link in c['links']:
    src=link.get('icon','')
    if src.startswith('data:image/'):
     register(src)['uses'].append(f"{c['name']} › {link['name']}")
  return entries

 def delete_media(self, key):
  # Recalcul sous LOCK : ne jamais accepter un chemin ou un compteur du client.
  entry=self.media_inventory().get(key)
  if not entry or not entry['files']: raise ValueError('Fichier introuvable')
  if entry['uses']: raise ValueError('Média encore utilisé. Actualise la médiathèque.')
  for name in entry['files']:
   (self.data/name).unlink()

# Un objet par espace, jamais d’espace actif global partagé entre requêtes.
WORKSPACES={}
def resolve(path):
 match=re.fullmatch(r'/w/([a-z0-9-]+)(/.*)',path)
 key,path=match.groups() if match else ('personal',path)
 with LOCK:
  if key not in spaces(): raise ValueError('Espace introuvable')
  if key not in WORKSPACES: WORKSPACES[key]=Workspace(key)
  return WORKSPACES[key],path

class H(BaseHTTPRequestHandler):
 def out(self,b,typ='application/json',status=200):
  if isinstance(b,str): b=b.encode()
  self.send_response(status); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: http: https:; media-src blob:; frame-src https:; connect-src 'self'; base-uri 'none'; form-action 'none'"); self.end_headers(); self.wfile.write(b)
 def js(self,obj,status=200): self.out(json.dumps(obj,ensure_ascii=False),status=status)
 def do_GET(self):
  try:
   u=urllib.parse.urlsplit(self.path)
   if u.path=='/api/health': return self.js({'app':'KiDashly','version':9,'release':'2.0'})
   page=re.fullmatch(r'(?:/w/([a-z0-9-]+))?(/|/live/?|/api/live-version)',u.path)
   if page:
    names=spaces()
    if (page[1] or 'personal') not in names:
     if page[2]=='/api/live-version': return self.js({'version':None})
     self.send_response(302)
     self.send_header('Location',prefix(next(iter(names)))+page[2])
     self.send_header('Cache-Control','no-store')
     self.end_headers()
     return
   ws,path=resolve(u.path)
   if path=='/api/spaces': return self.js(space_index())
   if path=='/':
    page=(ROOT/'editor.html').read_bytes().replace(b'</style>',(ROOT/'reader.css').read_bytes()+b'</style>',1)
    return self.out(with_reader(page),'text/html; charset=utf-8')
   if path=='/api/data':
    with LOCK: return self.js({'spaces':spaces(),'current':ws.key,'data':ws.load(),'folder':str(ws.data),'published':ws.live_page() is not None})
   if path=='/api/media':
    with LOCK: entries=list(ws.media_inventory().values())
    return self.js({'items':entries})
   if path in ('/live','/live/'):
    b=ws.live_page()

    page=live_render(b,ws.key)
    if b and b'data-rss=' in b: page=with_reader(page)
    return self.out(page,'text/html; charset=utf-8')
   if path=='/api/live-version':
    b=ws.live_page(); return self.js({'version':live_version(b) if b is not None else None})
   if path=='/home.html': return self.out((ws.data/'home.html').read_bytes(),'text/html; charset=utf-8')
   if path=='/api/icons':
    q=urllib.parse.parse_qs(u.query); return self.js(ws.icons.search(q.get('q',[''])[0],q.get('prefix',[''])[0]))
   if path=='/api/collections': return self.js({'prefixes':ws.icons.collections()})
   if path=='/api/icon':
    name=urllib.parse.parse_qs(u.query).get('name',[''])[0]
    with LOCK: icon=ws.icons.get(name)
    return self.out(icon,'image/svg+xml')
   self.js({'error':'Introuvable'},404)
  except Exception as e: self.js({'error':str(e)},500)
 def do_POST(self):
  try:
   if self.headers.get('Origin') not in (f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'): return self.js({'error':'Origine refusée'},403)
   n=int(self.headers.get('Content-Length',0)); assert 0<n<100_000_000
   d=json.loads(self.rfile.read(n))
   ws,path=resolve(urllib.parse.urlsplit(self.path).path)
   if path.startswith('/api/rss/'):
    if self.headers.get('Origin')!='http://'+self.headers.get('Host','') or self.headers.get_content_type()!='application/json':
     return self.js({'error':'Requête RSS refusée'},403)
    try:
     if path=='/api/rss/audio': return self.out(*rss.audio(ws.data,d))
     result=rss.handle(ws.data,path.split('/')[-1],d)
    except (ValueError,OSError) as exc: return self.js({'error':str(exc)},400)
    return self.js(result)
   if path=='/api/spaces/manage':
    try: result=manage_spaces(d)
    except ValueError as error: return self.js({'error':str(error)},400)
    return self.js(result)
   if path in ('/api/spaces/create','/api/spaces/rename'):
    return self.js(update_space(ws.key,path.split('/')[-1],d['name']))
   if path.startswith('/api/agenda/'):
    if self.headers.get('Host') not in ('127.0.0.1:%d'%self.server.server_port,'localhost:%d'%self.server.server_port):
     return self.js({'error':'Hôte refusé'},403)
    return self.js(ws.agenda.handle(path.split('/')[-1],d))
   if path=='/api/media/delete':
    with LOCK: ws.delete_media(d['id'])
    return self.js({'ok':True})
   if path=='/api/import': return self.js(parse_bookmarks(d['html']))
   if path=='/api/download-collection': return self.js(ws.icons.download(d['prefix']))
   if path=='/api/collection': return self.js(ws.icons.install(d))
   if path=='/api/image':
    src=d['src']
    if src.startswith('data:image/'): result=local_image(src)
    elif src.lstrip().startswith('<svg'): result=data_image(svg_clean(src.encode()),'image/svg+xml')
    elif urllib.parse.urlsplit(src).scheme in ('http','https'): result=data_image(*fetch(src))
    else: raise ValueError('Source image invalide')
    return self.js({'image':result})
   if path=='/api/save':
    with LOCK:
     if 'data' in d and 'html' in d:
      if not isinstance(d['html'],str) or not d['html'].startswith('<!doctype html>'): raise ValueError('HTML de publication invalide')
      ws.save(d['data']); atomic(ws.data/'live.html',d['html'])
     else: ws.save(d)
     rss.sync_widgets(ws.data,d.get('data',d))
    return self.js({'ok':True})
   if path=='/api/export': atomic(ws.data/'home.html',d['html']); return self.js({'path':str(ws.data/'home.html'),'url':(ws.data/'home.html').as_uri()})
   self.js({'error':'Introuvable'},404)
  except Exception as e: self.js({'error':str(e)},500)
if __name__=='__main__':
 server=ThreadingHTTPServer(('127.0.0.1',PORT),H)
 url=f'http://127.0.0.1:{PORT}'
 print('Éditeur : '+url+'\nLecture seule : '+url+'/live\nDonnées : '+str(DATA),flush=True)
 if not os.environ.get('KIDASHLY_NO_BROWSER'): threading.Timer(.5,lambda:webbrowser.open(url)).start()
 scheduler.start(rss_paths)
 server.serve_forever()
