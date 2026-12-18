import json
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from xml.etree import ElementTree as ET
from .network import link, LIMIT


def xml(raw):
    if len(raw)>LIMIT or b'\x00' in raw or re.search(br'<!\s*(DOCTYPE|ENTITY)',raw,re.I):
        raise ValueError('XML non accepté')
    try:
        root=ET.fromstring(raw)
    except ET.ParseError:
        raise ValueError('Document XML invalide')
    if sum(1 for _ in root.iter())>100000:
        raise ValueError('Document trop complexe')
    return root


def stamp(value):
    for parse in (lambda s:datetime.fromisoformat(s.replace('Z','+00:00')),parsedate_to_datetime):
        try:
            d=parse(value or '')
            return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())
        except (ValueError,TypeError,OverflowError,OSError):
            pass
    return 0


class Text(HTMLParser):
    """Le texte, les liens et les images sont transmis séparément, jamais le HTML distant."""
    def __init__(self, base):
        super().__init__()
        self.base=base
        self.parts=[]
        self.images=[]
        self.links=[]
        self.feeds=[]
        self.icon=''
        self.skip=0
        self.article=0
        self.inside=[]
        self.blocked=False

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ('script','style','iframe','object','svg','template','noscript','nav','footer','form'):
            self.skip+=1
        if self.skip:
            return
        if tag in ('article','main'):
            self.article+=1
        if tag in ('br','p','li','div','h1','h2','h3','h4','blockquote'):
            self.handle_data('\n')
        if tag=='meta' and a.get('name') in ('robots','googlebot') and re.search('noarchive|noindex|nosnippet',a.get('content') or '',re.I):
            self.blocked=True
        if tag not in ('img','a','link'):
            return
        target=link(a.get('href' if tag!='img' else 'src'),self.base)
        if not target:
            return
        if tag=='img' and not any(str(a.get(k)) in ('0','1','2') for k in ('width','height')):
            self.images.append(target)
        if tag=='a':
            self.links.append(target)
        if tag=='link':
            rel=(a.get('rel') or '').lower()
            if 'alternate' in rel and re.search('rss|atom|feed.json|application/json',a.get('type') or '',re.I):
                self.feeds.append(target)
            if 'icon' in rel:
                self.icon=target

    def handle_endtag(self,tag):
        if tag in ('script','style','iframe','object','svg','template','noscript','nav','footer','form'):
            self.skip=max(0,self.skip-1)
        if tag in ('article','main'):
            self.article=max(0,self.article-1)

    def handle_data(self,data):
        if not self.skip:
            self.parts.append(data)
            if self.article:
                self.inside.append(data)

    def text(self):
        return re.sub(r'\n\s*\n+','\n\n',''.join(self.parts)).strip()[:100000]


def text(raw,base):
    doc=Text(base)
    doc.feed(str(raw or '')[:200000])
    doc.close()
    return doc


def tag(el):
    return el.tag.split('}')[-1].lower()


def val(el,*keys):
    for key in keys:
        for child in el:
            if tag(child)==key:
                return ''.join(child.itertext()).strip()
    return ''


def parse(raw,base):
    if not raw or len(raw)>LIMIT:
        raise ValueError('Flux vide ou trop volumineux')
    rows=[]
    def add(guid,title,url,date,summary,body,author='',image='',media='',language='',kind=''):
        url=link(url,base)
        doc=text(body or summary,url or base)
        title=text(title,base).text()[:500] or doc.text()[:90] or url
        if not title:
            return
        rows.append(dict(guid=str(guid or url or title)[:4000],title=title,url=url,
            published=stamp(date),summary=(text(summary,base).text() or doc.text())[:900],
            body=doc.text(),author=str(author or '')[:400],image=link(image,base) or next(iter(doc.images),''),
            images=list(dict.fromkeys(doc.images))[:20],links=list(dict.fromkeys(doc.links))[:40],
            media=link(media,base),kind=kind,language=str(language or '')[:30]))
    if raw.lstrip().startswith(b'{'):
        feed=json.loads(raw)
        if not str(feed.get('version','')).startswith('https://jsonfeed.org/version/') or not isinstance(feed.get('items'),list):
            raise ValueError('JSON Feed invalide')
        title,description,icon=feed.get('title'),feed.get('description'),feed.get('favicon') or feed.get('icon')
        for item in feed['items'][:1000]:
            author=(item.get('authors') or [item.get('author') or {}])[0]
            media=(item.get('attachments') or [{}])[0]
            add(item.get('id'),item.get('title'),item.get('url') or item.get('external_url'),
                item.get('date_published') or item.get('date_modified'),item.get('summary'),
                item.get('content_html') or item.get('content_text'),author.get('name'),item.get('image'),
                media.get('url'),item.get('language') or feed.get('language'),media.get('mime_type',''))
    else:
        root=xml(raw)
        channel=next((e for e in root if tag(e)=='channel'),root)
        if tag(root) not in ('feed','rss','rdf') or (tag(root)=='rss' and channel is root):
            raise ValueError('Aucun flux RSS ou Atom reconnu')
        title,description,icon=val(channel,'title'),val(channel,'description','subtitle'),val(channel,'icon','logo')
        for item in [e for e in (root if tag(root)=='rdf' else channel) if tag(e) in ('entry','item')][:1000]:
            url=val(item,'link')
            image=media=kind=''
            for el in item.iter():
                a=el.attrib
                if tag(el)=='link' and a.get('rel','alternate')=='alternate' and a.get('href'):
                    url=a['href']
                if tag(el)=='thumbnail' or a.get('medium')=='image' or a.get('type','').startswith('image/'):
                    image=a.get('url',image)
                elif tag(el)=='enclosure' or a.get('rel')=='enclosure' or tag(el)=='content' and a.get('url'):
                    media=a.get('url') or a.get('href')
                    kind=a.get('type','')
            add(val(item,'guid','id'),val(item,'title'),url,val(item,'published','pubdate','date','updated'),
                val(item,'description','summary'),val(item,'encoded','content'),val(item,'creator','author'),
                image,media,val(channel,'language') or root.get('{http://www.w3.org/XML/1998/namespace}lang'),kind)
    if not title and not rows:
        raise ValueError('Flux sans titre ni article')
    return dict(name=text(title,base).text()[:200] or base,description=text(description,base).text()[:600],
                icon=link(icon,base) or link('/favicon.ico',base),items=rows)
