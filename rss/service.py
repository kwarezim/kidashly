import base64
import hashlib
import json
import re
import sqlite3
import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from . import database as store, scheduler, subscriptions, search, rules, opml, network, parser, notifications


def audio(root,data):
    with store.db(root/'rss.sqlite3') as c:
        row=c.execute('SELECT media FROM articles WHERE id=?',(data.get('id'),)).fetchone()
    if not row or not row[0]:
        raise ValueError('Média introuvable')
    raw,meta=network.download(row[0],limit=50_000_000)
    if not raw or meta['mime'] not in ('audio/mpeg','audio/mp4','audio/ogg','audio/wav','audio/x-m4a'):
        raise ValueError('Format audio non pris en charge')
    return raw,meta['mime']


def public_text(url):
    url=network.clean(url)
    rules_url=network.clean('/robots.txt',url)
    robots=RobotFileParser()
    try:
        raw,_=network.download(rules_url,limit=500000)
        robots.parse(raw.decode('utf-8','replace').splitlines())
        if not robots.can_fetch('KiDashly',url):
            raise ValueError('Extraction refusée par le site')
    except ValueError as error:
        if str(error)!='Serveur distant : HTTP 404':
            raise
    raw,meta=network.download(url)
    if meta['final']!=url or meta['mime']!='text/html':
        raise ValueError('Page non accessible directement')
    doc=parser.text(raw.decode('utf8','replace'),url)
    if doc.blocked or not doc.inside:
        raise ValueError('Aucun texte public extractible')
    return ''.join(doc.inside).strip()


def cache_size(folder):
    return sum(p.stat().st_size for p in folder.glob('*.img') if not p.is_symlink())


def image(folder,url):
    cache=folder/'rss-images'
    cache.mkdir(exist_ok=True)
    path=cache/(hashlib.sha256(url.encode()).hexdigest()+'.img')
    if path.is_symlink() or cache.is_symlink():
        raise ValueError('Cache non valide')
    if path.exists():
        return path.read_text()
    raw,_=network.download(url,limit=2000000)
    if not raw.startswith((b'\x89PNG\r\n',b'\xff\xd8\xff',b'GIF8',b'RIFF',b'\0\0\1\0')):
        raise ValueError('Image non prise en charge')
    from enhancements import data_image
    value=data_image(raw)
    if cache_size(cache)<100000000:
        path.write_text(value)
    return value


def sync_widgets(folder,data):
    widgets=[x['rss'] for x in data.get('categories',[]) if x.get('rss')]
    path=folder/'rss.sqlite3'
    if widgets or path.exists():
        with store.db(path) as c:
            store.put(c,'widgets',widgets)


def snapshot(c,path,restore):
    file=path.with_suffix('.backup')
    if file.is_symlink():
        raise ValueError('Sauvegarde non valide')
    if restore and not file.is_file():
        raise ValueError('Aucune sauvegarde')
    other=sqlite3.connect(file)
    try:
        if restore:
            if other.execute('pragma integrity_check').fetchone()[0]!='ok' or other.execute('pragma user_version').fetchone()[0]!=1:
                raise ValueError('Sauvegarde incompatible')
            other.backup(c)
        else:
            c.backup(other)
    finally:
        other.close()


def handle(folder,action,d):
    path=folder/'rss.sqlite3'
    if action=='inspect':
        return subscriptions.inspect(d['url'])
    if action=='extract':
        with store.db(path) as c:
            url=c.execute('SELECT url FROM articles WHERE id=?',(d['id'],)).fetchone()[0]
        return dict(text=public_text(url))
    if action=='image':
        with store.db(path) as c:
            if not store.settings(c)['images']:
                raise ValueError('Images distantes désactivées')
        return dict(src=image(folder,d['url']))
    with store.db(path) as c:
        config=store.settings(c)
        if action=='info':
            feeds=list(map(dict,c.execute("""SELECT f.*,count(a.id) AS total,coalesce(sum(1-s.seen),0) AS unread,
                max(a.published) AS latest FROM feeds f LEFT JOIN articles a ON a.feed=f.id
                LEFT JOIN state s ON s.id=a.id GROUP BY f.id ORDER BY rank,f.id""")))
            with scheduler.lock:
                busy=[i for p,i in scheduler.pending if p==path]
            stats=dict(c.execute('SELECT count(*) AS total,sum(1-seen) AS unread,sum(visited>0) AS visited,sum(star) AS stars FROM state').fetchone())
            tags=sorted({t for row in c.execute("SELECT DISTINCT tags FROM state WHERE tags<>''") for t in row[0].split(',') if t})
            return dict(feeds=feeds,config=config,busy=busy,stats=stats,tags=tags,size=path.stat().st_size,
                        cache=cache_size(folder/'rss-images'),backup=path.with_suffix('.backup').exists())
        if action=='query':
            return search.articles(c,d)
        if action=='article':
            row=c.execute('SELECT a.*,s.*,f.name AS source'+store.BASE+' WHERE a.id=?',(d['id'],)).fetchone()
            if not row:
                raise ValueError('Article indisponible')
            return dict(row)
        if action=='subscribe':
            ident=subscriptions.subscribe(c,d)
            c.commit()
            scheduler.enqueue(path,[ident])
            return dict(id=ident)
        if action=='refresh':
            scheduler.enqueue(path,d.get('ids') or [r[0] for r in c.execute('SELECT id FROM feeds WHERE enabled')])
        elif action=='order':
            c.executemany('UPDATE feeds SET rank=? WHERE id=?',enumerate(d['ids']))
        elif action=='remove':
            ident=d['id']
            if c.execute("SELECT 1 FROM articles a JOIN state s USING(id) WHERE a.feed=? AND (star OR later OR note<>'')",(ident,)).fetchone():
                raise ValueError('Articles protégés présents. Désactive la source pour conserver ces articles.')
            c.execute('DELETE FROM feeds WHERE id=?',(ident,))
        elif action=='state':
            if 'ids' in d:
                ids=d['ids']
            else:
                sql,args=search.where(d['filter'])
                order=search.ordering(d['filter'])
                ids=[r[0] for r in c.execute('SELECT a.id'+store.BASE+sql+' ORDER BY '+order+',a.id DESC',args)]
                if d.get('range'):
                    if d['anchor'] not in ids:
                        raise ValueError('Article absent du filtre actif')
                    pivot=ids.index(d['anchor'])
                    ids=ids[:pivot] if d['range']=='above' else ids[pivot+1:]
            values=d['values']
            undo=[]
            if d.get('undo'):
                for ident in ids:
                    row=c.execute('SELECT * FROM state WHERE id=?',(ident,)).fetchone()
                    if row:
                        undo.append([ident,{k:row[k] for k in values}])
            store.change(c,ids,values)
            return dict(undo=undo,count=len(ids))
        elif action=='undo':
            for ident,values in d['undo']:
                store.change(c,[ident],values)
        elif action=='opml':
            return dict(text=opml.encode(c.execute('SELECT * FROM feeds ORDER BY rank,id')))
        elif action=='import':
            entries=opml.decode(d['text'])
            if len(entries)>2000:
                raise ValueError('Maximum 2 000 sources par import')
            ids=[]
            for item in entries:
                if not c.execute('SELECT 1 FROM feeds WHERE url=?',(item['url'],)).fetchone():
                    ids.append(subscriptions.subscribe(c,item))
            c.commit()
            scheduler.enqueue(path,ids)
            return dict(count=len(ids),duplicates=len(entries)-len(ids))
        elif action=='setting':
            store.put(c,d['key'],d['value'])
            if d['key']=='days':
                store.cleanup(c)
        elif action=='test':
            count=0
            samples=[]
            for row in c.execute('SELECT a.*,f.name AS source,f.folder'+store.BASE+' ORDER BY published DESC'):
                if rules.matches(row,d):
                    count+=1
                    if count<=10:
                        samples.append(row['title'])
            return dict(count=count,samples=samples)
        elif action=='notices':
            return dict(items=notifications.collect(c,config))
        elif action in ('backup','restore'):
            snapshot(c,path,action=='restore')
        elif action=='clear':
            cache=folder/'rss-images'
            if not cache.is_symlink():
                for p in cache.glob('*.img'):
                    if re.fullmatch('[a-f0-9]{64}.img',p.name) and not p.is_symlink():
                        p.unlink()
        else:
            raise ValueError('Opération RSS inconnue')
    return {}
