import time


def collect(c,config):
    prefs=config['notify']
    if not prefs.get('enabled'):
        return []
    now=time.localtime()
    hour=now.tm_hour
    start,end=int(prefs.get('start',22)),int(prefs.get('end',8))
    if (start<=hour<end if start<=end else hour>=start or hour<end):
        return []
    if prefs.get('daily'):
        day=time.strftime('%Y-%m-%d',now)
        if hour<int(prefs.get('hour',9)) or prefs.get('sent')==day:
            return []
        prefs['sent']=day
        from .database import put
        put(c,'notify',prefs)
    rows=c.execute('SELECT a.id,a.title FROM notices n JOIN articles a USING(id) JOIN state s USING(id) WHERE NOT seen AND NOT hidden ORDER BY published DESC').fetchall()
    c.execute('DELETE FROM notices')
    return list(map(dict,rows))
