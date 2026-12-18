import json
import re
import time
from . import parser, network, rules
from .database import db, index, settings, cleanup

INTERVALS=(0,5,15,30,60,180,360,720,1440)


def inspect(url):
    raw,meta=network.download(url)
    if meta['mime']=='text/html' or re.search(br'<html\b',raw[:1500],re.I):
        page=parser.text(raw[:200000].decode('utf-8','replace'),meta['final'])
        if not page.feeds:
            raise ValueError('Aucun flux annoncé par ce site. Indique son URL RSS ou Atom.')
        return {'choices':list(dict.fromkeys(page.feeds))[:30]}
    feed=parser.parse(raw,meta['final'])
    return dict(url=network.clean(url),name=feed['name'],description=feed['description'],
                icon=feed['icon'],titles=[a['title'] for a in feed['items'][:5]])


def subscribe(c,data):
    url=network.clean(data['url'])
    ident=data.get('id')
    if c.execute('SELECT 1 FROM feeds WHERE url=? AND id<>?',(url,ident or 0)).fetchone():
        raise ValueError('Déjà abonné à cette adresse.')
    name=data.get('name','').strip() or url
    folder='/'.join(filter(None,map(str.strip,data.get('folder','').split('/'))))
    interval=int(data.get('interval',30))
    if interval not in INTERVALS:
        raise ValueError('Fréquence invalide')
    if ident:
        c.execute('UPDATE feeds SET name=?,folder=?,interval=?,enabled=?,next=0,etag="",modified="",url=? WHERE id=?',
                  (name,folder,interval,int(bool(data.get('enabled',True))),url,ident))
        for row in c.execute('SELECT id FROM articles WHERE feed=?',(ident,)).fetchall():
            index(c,row[0])
        return ident
    return c.execute('INSERT INTO feeds(url,name,folder,interval,rank) VALUES(?,?,?,?, (SELECT coalesce(max(rank),0)+1 FROM feeds))',
                     (url,name,folder,interval)).lastrowid


def save_items(c,source,feed,now,config):
    added=0
    for article in feed['items']:
        a=dict(article)
        a['published']=a['published'] or now
        for key in ('links','images'):
            a[key]=json.dumps(a[key])
        a['feed']=source['id']
        if c.execute('SELECT 1 FROM retired WHERE feed=? AND guid=?',(a['feed'],a['guid'])).fetchone():
            continue
        result=c.execute('INSERT OR IGNORE INTO articles ('+','.join(a)+') VALUES ('+','.join('?'*len(a))+')',tuple(a.values()))
        if not result.rowcount:
            continue
        added+=1
        ident=result.lastrowid
        c.execute('INSERT INTO state(id) VALUES(?)',(ident,))
        a.update(id=ident,source=source['name'],folder=source['folder'])
        alert=rules.apply(c,a,config)
        index(c,ident)
        if source['updated'] and (alert or interested(source,a,config)):
            c.execute('INSERT INTO notices VALUES(?)',(ident,))
    return added


def interested(source,article,config):
    notify=config['notify']
    if not notify.get('enabled'):
        return False
    terms=[t.strip().casefold() for t in notify.get('keywords','').split(',') if t.strip()]
    if terms and not any(t in article['title'].casefold() for t in terms):
        return False
    for w in config['widgets']:
        if not w.get('notify'):
            continue
        if not w.get('feeds') and not w.get('folders') or source['id'] in w.get('feeds',[]):
            return True
        if any((source['folder']+'/').startswith(f+'/') for f in w.get('folders',[])):
            return True
    return False


def refresh(path,ident):
    now=int(time.time())
    with db(path) as c:
        row=c.execute('SELECT * FROM feeds WHERE id=? AND enabled=1',(ident,)).fetchone()
        if not row or row['until']>now:
            return
        source=dict(row)
    try:
        raw,meta=network.download(source['url'],source)
        feed=parser.parse(raw,meta['final']) if raw is not None else None
        match=re.search(r'max-age\s*=\s*(\d+)',meta['cache'],re.I)
        until=now+min(int(match[1]),604800) if match else parser.stamp(meta['expires'])
        with db(path) as c:
            c.execute('BEGIN IMMEDIATE')
            if not c.execute('SELECT 1 FROM feeds WHERE id=? AND enabled AND url=?',(ident,source['url'])).fetchone():
                return
            config=settings(c)
            added=save_items(c,source,feed,now,config) if feed else 0
            c.execute("""UPDATE feeds SET updated=?,attempt=?,errors=0,error='',until=?,next=0,
                      final=?,etag=?,modified=?,description=?,icon=? WHERE id=?""",
                      (now,now,until,meta['final'],meta['etag'] or (source['etag'] if not feed else ''),
                       meta['modified'] or (source['modified'] if not feed else ''),
                       feed['description'] if feed else source['description'],feed['icon'] if feed else source['icon'],ident))
            c.execute("INSERT INTO history VALUES(?,?,'',?)",(ident,now,added))
            cleanup(c)
    except Exception as exc:
        error=str(exc)[:240] if isinstance(exc,ValueError) else 'Échec de connexion ou de lecture du flux'
        delay=min(86400,300*2**min(source['errors'],9))
        with db(path) as c:
            c.execute('UPDATE feeds SET error=?,errors=errors+1,attempt=?,next=? WHERE id=? AND url=?',
                      (error,now,now+delay,ident,source['url']))
            c.execute('INSERT INTO history VALUES(?,?,?,0)',(ident,now,error))
