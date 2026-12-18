import sqlite3
import time
import json
from contextlib import contextmanager, closing

SCHEMA="""
CREATE TABLE IF NOT EXISTS feeds(
 id INTEGER PRIMARY KEY AUTOINCREMENT,url TEXT UNIQUE NOT NULL,name TEXT,description TEXT,icon TEXT,
 folder TEXT DEFAULT '',rank INTEGER DEFAULT 0,enabled INTEGER DEFAULT 1, interval INTEGER DEFAULT 30,
 updated INTEGER DEFAULT 0,attempt INTEGER DEFAULT 0,errors INTEGER DEFAULT 0,error TEXT DEFAULT '',
 next INTEGER DEFAULT 0,until INTEGER DEFAULT 0,final TEXT,etag TEXT,modified TEXT);
CREATE TABLE IF NOT EXISTS articles(
 id INTEGER PRIMARY KEY AUTOINCREMENT,feed INTEGER NOT NULL REFERENCES feeds(id) ON DELETE CASCADE,
 guid TEXT NOT NULL,title TEXT,url TEXT,published INTEGER,summary TEXT,body TEXT,author TEXT,image TEXT,
 images TEXT,links TEXT,media TEXT,kind TEXT,language TEXT, UNIQUE(feed,guid));
CREATE INDEX IF NOT EXISTS dates ON articles(published DESC,id DESC);
CREATE TABLE IF NOT EXISTS state(
 id INTEGER PRIMARY KEY REFERENCES articles(id) ON DELETE CASCADE,seen INTEGER DEFAULT 0,
 star INTEGER DEFAULT 0,later INTEGER DEFAULT 0,archived INTEGER DEFAULT 0,hidden INTEGER DEFAULT 0,
 tags TEXT DEFAULT '',note TEXT DEFAULT '',color TEXT DEFAULT '',position INTEGER DEFAULT 0,
 visited INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
CREATE TABLE IF NOT EXISTS history(feed INTEGER,stamp INTEGER,error TEXT,added INTEGER);
CREATE TABLE IF NOT EXISTS notices(id INTEGER PRIMARY KEY REFERENCES articles(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS retired(feed INTEGER REFERENCES feeds(id) ON DELETE CASCADE,guid TEXT,PRIMARY KEY(feed,guid));
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(title,summary,body,author,source,note,tags,tokenize='unicode61 remove_diacritics 2');
CREATE TRIGGER IF NOT EXISTS drop_search AFTER DELETE ON articles BEGIN
 DELETE FROM search WHERE rowid=old.id; END;
PRAGMA user_version=1;
"""
BASE=""" FROM articles a JOIN state s ON s.id=a.id JOIN feeds f ON f.id=a.feed """
DEFAULTS=dict(days=90,images=False,prefs={},rules=[],searches=[],folders=[],widgets=[],notify={})


@contextmanager
def db(path):
    with closing(sqlite3.connect(path,timeout=10)) as con:
        con.row_factory=sqlite3.Row
        con.execute('PRAGMA foreign_keys=ON')
        if con.execute('PRAGMA user_version').fetchone()[0]==0:
            con.executescript(SCHEMA)
        with con:
            yield con


def settings(c):
    return {**DEFAULTS,**{k:json.loads(v) for k,v in c.execute('SELECT key,value FROM settings')}}


def put(c,key,value):
    if key not in DEFAULTS:
        raise ValueError('Préférence inconnue')
    c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(key,json.dumps(value)))


def index(c,ident):
    c.execute('INSERT OR REPLACE INTO search(rowid,title,summary,body,author,source,note,tags) '
              'SELECT a.id,a.title,a.summary,a.body,a.author,f.name,s.note,s.tags'+BASE+' WHERE a.id=?',(ident,))


def change(c,ids,values):
    allowed={'seen','star','later','archived','hidden','tags','note','color','position','visited'}
    if not values or set(values)-allowed:
        raise ValueError('Modification inconnue')
    sql='UPDATE state SET '+','.join(k+'=?' for k in values)+' WHERE id=?'
    for i in ids:
        c.execute(sql,(*values.values(),i))
        if 'tags' in values or 'note' in values:
            index(c,i)


def cleanup(c):
    days=int(settings(c)['days'])
    if days not in (0,7,30,90,180,365):
        raise ValueError('Durée invalide')
    if days:
        where=" WHERE a.published<? AND NOT s.star AND NOT s.later AND s.note=''"
        args=(int(time.time())-days*86400,)
        c.execute('INSERT OR IGNORE INTO retired SELECT a.feed,a.guid'+BASE+where,args)
        c.execute('DELETE FROM articles WHERE id IN (SELECT a.id'+BASE+where+')',args)
    c.execute('DELETE FROM history WHERE stamp<?',(int(time.time())-90*86400,))
