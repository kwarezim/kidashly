import re
import time
from .database import BASE


def expression(query):
    if len(query)>500:
        raise ValueError('Recherche trop longue')
    tokens=re.findall(r'"[^"]+"|[()]|[^\s()"]+',query)
    params=[]
    def term(depth):
        if depth>20 or not tokens:
            raise ValueError('Expression incomplète')
        token=tokens.pop(0)
        if token=='NOT':
            return 'NOT ('+term(depth+1)+')'
        if token=='(':
            result=group(depth+1)
            if not tokens or tokens.pop(0)!=')':
                raise ValueError('Parenthèse manquante')
            return '('+result+')'
        if token in ('AND','OR',')'):
            raise ValueError('Opérateur mal placé')
        params.append('"'+token.strip('"')+'"')
        return 'a.id IN (SELECT rowid FROM search WHERE search MATCH ?)'
    def group(depth):
        result=term(depth)
        while tokens and tokens[0]!=')':
            op=tokens.pop(0) if tokens[0] in ('AND','OR') else 'AND'
            result+=' '+op+' '+term(depth)
        return result
    sql=group(0)
    if tokens:
        raise ValueError('Expression mal formée')
    return '('+sql+')',params


def where(q):
    tests=['1']
    values=[]
    def cond(sql,*args):
        tests.append(sql)
        values.extend(args)
    mode=q.get('mode')
    if mode!='hidden':
        cond('NOT s.hidden')
    if mode not in ('archived','star','later','note','history','hidden','all'):
        cond('NOT s.archived')
    if mode in ('star','later','archived','hidden'):
        cond('s.'+mode)
    if mode=='note':
        cond("s.note<>''")
    if mode=='history':
        cond('s.visited>0')
    if mode=='today':
        cond("date(a.published,'unixepoch','localtime')=date('now','localtime')")
    if q.get('unread') or mode=='unread':
        cond('NOT s.seen')
    if q.get('read'):
        cond('s.seen')
    if q.get('star'):
        cond('s.star')
    for key in ('image','media'):
        if q.get(key):
            cond("a."+key+"<>''")
    for key in ('from','to'):
        if q.get(key):
            cond("date(a.published,'unixepoch','localtime')"+('>=?' if key=='from' else '<=?'),q[key])
    if q.get('tag'):
        cond("instr(','||s.tags||',',?)>0",','+q['tag']+',')
    if q.get('language'):
        cond('a.language LIKE ?',q['language']+'%')
    if q.get('before'):
        cond('a.published<?',q['before'])
    if q.get('feed'):
        cond('a.feed=?',int(q['feed']))
    if q.get('folder'):
        cond("instr(f.folder||'/',?)=1",q['folder']+'/')
    sources=[]
    for i in q.get('feeds',[]):
        sources.append('a.feed=?')
        values.append(int(i))
    for folder in q.get('folders',[]):
        sources.append("instr(f.folder||'/',?)=1")
        values.append(folder+'/')
    if sources:
        cond('('+' OR '.join(sources)+')')
    if q.get('query','').strip():
        sql,args=expression(q['query'])
        cond(sql,*args)
    return ' WHERE '+' AND '.join(tests),values


def ordering(q):
    return 's.visited DESC' if q.get('mode')=='history' else ('a.published ASC' if q.get('asc') else 'a.published DESC')


def articles(c,q):
    sql,args=where(q)
    order=ordering(q)
    total,unread=c.execute('SELECT count(*),coalesce(sum(1-s.seen),0)'+BASE+sql,args).fetchone()
    query=('SELECT s.*,a.feed,a.title,a.summary,a.url,a.image,a.author,a.published,a.media,a.kind,'
           'a.language,length(a.body) AS chars,f.name AS source,f.icon'+BASE+sql+
           ' ORDER BY '+order+',a.id DESC LIMIT ? OFFSET ?')
    items=c.execute(query,(*args,max(1,min(200,int(q.get('limit',60)))),max(0,int(q.get('offset',0)))))
    return dict(total=total,unread=unread,items=list(map(dict,items)))
