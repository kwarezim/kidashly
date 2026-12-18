import base64, json, re, urllib.request, urllib.parse, hashlib, uuid, ssl
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET
HOSTS=('https://api.iconify.design','https://api.simplesvg.com','https://api.unisvg.com')
NAME=re.compile(r'[a-z0-9-]+:[a-z0-9-]+')

def download_context():
 context=ssl.create_default_context()
 # Les installations python.org sur macOS peuvent ne pas avoir de bundle OpenSSL.
 paths=ssl.get_default_verify_paths()
 system_bundle=Path('/etc/ssl/cert.pem')
 if not paths.cafile and not paths.capath and system_bundle.is_file():
  context.load_verify_locations(cafile=str(system_bundle))
 return context

def fetch(url, limit=3_000_000, timeout=5):
 req=urllib.request.Request(url,headers={'User-Agent':'KiDashly/1.2','Accept':'*/*'})
 with urllib.request.urlopen(req,timeout=timeout,context=download_context()) as r:
  b=r.read(limit+1)
  if len(b)>limit: raise ValueError('Image ou réponse trop volumineuse')
  return b,r.headers.get_content_type()

def remote(path):
 errors=[]
 for host in HOSTS:
  try: return fetch(host+path)[0]
  except Exception as e: errors.append(str(e))
 raise ValueError('Iconify inaccessible sur les trois serveurs. Utilisez le téléchargement SVG ou le catalogue local. '+errors[-1])

def svg_clean(b):
 if len(b)>3_000_000 or b'<!DOCTYPE' in b.upper() or b'<!ENTITY' in b.upper(): raise ValueError('SVG non accepté')
 root=ET.fromstring(b)
 if root.tag.split('}')[-1]!='svg': raise ValueError('SVG invalide')
 for el in root.iter():
  if el.tag.split('}')[-1].lower() in ('script','foreignobject','iframe','style','animate','set','animatetransform','animatemotion'): raise ValueError('SVG actif non accepté')
  for k,v in el.attrib.items():
   key=k.split('}')[-1].lower()
   if key.startswith('on') or (key in ('href','src') and not v.startswith('#')) or re.search(r'url\s*\(\s*[\"\']?(?!#)[^)]',v,re.I) and 'url(' in v.lower() and not re.fullmatch(r'url\(#[\w.-]+\)',v): raise ValueError('Référence SVG externe non acceptée')
 return b

def data_image(b,typ=''):
 if b.startswith(b'\x89PNG\r\n\x1a\n'): typ='image/png'
 elif b.startswith(b'\xff\xd8\xff'): typ='image/jpeg'
 elif b[:6] in (b'GIF87a',b'GIF89a'): typ='image/gif'
 elif b[:4]==b'RIFF' and b[8:12]==b'WEBP': typ='image/webp'
 elif b[:4]==b'\x00\x00\x01\x00': typ='image/x-icon'
 elif typ=='image/svg+xml' or b'<svg' in b[:1000]: b=svg_clean(b); typ='image/svg+xml'
 else: raise ValueError('Format image non reconnu')
 return 'data:'+typ+';base64,'+base64.b64encode(b).decode()

def local_image(s):
 if not s.startswith('data:image/'): raise ValueError('Image locale attendue')
 head,encoded=s.split(',',1)
 if not head.endswith(';base64'): raise ValueError('Encodage image invalide')
 b=base64.b64decode(encoded,validate=True)
 if len(b)>3_000_000: raise ValueError('Image limitée à 3 Mo')
 return data_image(b,head[5:-7])

class Icons:
 def __init__(self,folder):
  self.folder=folder; folder.mkdir(exist_ok=True)
  self.catalog=folder/'collections'; self.catalog.mkdir(exist_ok=True)
 def install(self,d):
  p=d.get('prefix',''); icons=d.get('icons')
  if not re.fullmatch('[a-z0-9-]+',p) or not isinstance(icons,dict) or not icons: raise ValueError('Fichier Iconify JSON invalide')
  (self.catalog/(p+'.json')).write_text(json.dumps(d),encoding='utf-8'); return {'prefix':p,'count':len(icons)}
 def download(self,prefix):
  if not re.fullmatch('[a-z0-9-]+',prefix): raise ValueError('Collection invalide')
  url='https://raw.githubusercontent.com/iconify/icon-sets/master/json/'+prefix+'.json'
  d=json.loads(fetch(url,40_000_000,25)[0])
  if d.get('prefix')!=prefix: raise ValueError('Collection inattendue')
  return self.install(d)
 def collections(self):
  return [p.stem for p in self.catalog.glob('*.json')]
 def search(self,term,prefix):
  term=term.strip().lower(); local=[]
  translations={'maison':'home','train':'train','calendrier':'calendar','voiture':'car','dossier':'folder','soleil':'sun','courrier':'mail','musique':'music','photo':'camera','recherche':'search','ordinateur':'computer','sport':'sport','coeur':'heart'}
  term=translations.get(term,term)
  if not term: raise ValueError('Saisissez un mot-clé (ex. home, calendar, train)')
  if NAME.fullmatch(term): return {'icons':[term],'notice':'Identifiant direct'}
  for p in self.catalog.glob('*.json'):
   if prefix and p.stem!=prefix: continue
   d=json.loads(p.read_text()); local.extend(p.stem+':'+n for n in list(d['icons'])+list(d.get('aliases',{})) if term in n)
  for p in self.folder.glob('*.svg'):
   n=p.stem.replace('__',':',1)
   if (not prefix or n.startswith(prefix+':')) and term in n: local.append(n)
  if local: return {'icons':list(dict.fromkeys(local))[:64],'notice':'Catalogue local'}
  d=json.loads(remote('/search?'+urllib.parse.urlencode({'query':term,'limit':64,**({'prefix':prefix} if prefix else {})})))
  return {'icons':[n for n in d.get('icons',[]) if NAME.fullmatch(n)],'notice':'Iconify en ligne'}
 def get(self,name):
  if not NAME.fullmatch(name): raise ValueError('Identifiant attendu : iconoir:home')
  p,n=name.split(':'); cache=self.folder/(p+'__'+n+'.svg')
  if cache.exists(): return svg_clean(cache.read_bytes())
  coll=self.catalog/(p+'.json')
  if coll.exists():
   d=json.loads(coll.read_text()); item=d['icons'].get(n)
   if item is None:
    aliases=d.get('aliases',{}); seen=set(); chain=[]; parent=n
    while parent in aliases and parent not in seen:
     seen.add(parent); a=aliases[parent]; chain.append(a); parent=a.get('parent','')
    if parent in d['icons']:
     item=dict(d['icons'][parent])
     for a in reversed(chain):
      for key in ('width','height','left','top'):
       if key in a: item[key]=a[key]
      for key in ('hFlip','vFlip'):
       if key in a: item[key]=bool(item.get(key,False)) != bool(a[key])
      if 'rotate' in a: item['rotate']=(item.get('rotate',0)+a['rotate'])%4
   if item:
    w=item.get('width',d.get('width',24)); h=item.get('height',d.get('height',24)); left=item.get('left',d.get('left',0)); top=item.get('top',d.get('top',0))
    body=item['body'].replace('currentColor','#8daeff'); transforms=[]
    if item.get('hFlip'): transforms.append(f'translate({2*left+w} 0) scale(-1 1)')
    if item.get('vFlip'): transforms.append(f'translate(0 {2*top+h}) scale(1 -1)')
    if item.get('rotate'): transforms.append(f'rotate({90*item["rotate"]} {left+w/2} {top+h/2})')
    if transforms: body='<g transform="'+' '.join(transforms)+'">'+body+'</g>'
    b=svg_clean(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left} {top} {w} {h}" width="{w}" height="{h}">{body}</svg>'.encode())
   else: b=svg_clean(remote('/'+p+'/'+n+'.svg?color=%238daeff'))
  else: b=svg_clean(remote('/'+p+'/'+n+'.svg?color=%238daeff'))
  cache.write_bytes(b); return b

class Bookmarks(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True); self.stack=[]; self.pending=None; self.capture=None; self.buf=[]; self.attrs={}; self.groups={}; self.last=None; self.skipped=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag in ('h3','a','dd'):
   self.finish(); self.capture=tag; self.buf=[]; self.attrs=a
  elif tag=='dl':
   self.finish(); self.stack.append(self.pending or ''); self.pending=None
  elif tag in ('dt','p'): self.finish()
 def handle_endtag(self,tag):
  if tag==self.capture: self.finish()
  if tag=='dl':
   self.finish(); self.pending=None
   if self.stack: self.stack.pop()
 def handle_data(self,data):
  if self.capture: self.buf.append(data)
 def finish(self):
  tag=self.capture; self.capture=None; name=''.join(self.buf).strip(); a=self.attrs
  if tag=='h3': self.pending=name
  elif tag=='a':
   url=a.get('href','') or ''
   if not re.match(r'^(https?://|mailto:|file:)',url,re.I): self.skipped+=1; self.last=None; return
   group=' / '.join(x for x in self.stack if x) or 'Favoris importés'; icon=a.get('icon','') or ''
   if icon.startswith('data:image/'):
    try: icon=local_image(icon)
    except Exception: icon=''
   else: icon=a.get('icon_uri','') or icon; icon=icon if icon.startswith(('https://','http://')) else ''
   self.last={'id':str(uuid.uuid4()),'name':name or url,'url':url,'icon':icon,'comment':a.get('description','') or ''}; self.groups.setdefault(group,[]).append(self.last)
  elif tag=='dd' and self.last and name: self.last['comment']=name

def parse_bookmarks(html):
 p=Bookmarks(); p.feed(html); p.close(); p.finish(); return {'groups':[{'name':k,'links':v} for k,v in p.groups.items()],'skipped':p.skipped}
