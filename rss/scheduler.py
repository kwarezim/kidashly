import threading
import time
from concurrent.futures import ThreadPoolExecutor
from .database import db, settings
from .subscriptions import refresh, INTERVALS

pool=ThreadPoolExecutor(4)
lock=threading.Lock()
pending=set()


def enqueue(path,ids):
    def run(pair):
        try:
            refresh(*pair)
        finally:
            with lock:
                pending.discard(pair)
    with lock:
        for ident in ids:
            pair=(path,int(ident))
            if pair not in pending and len(pending)<128:
                pending.add(pair)
                pool.submit(run,pair)


def due(path):
    now=time.time()
    with db(path) as c:
        widgets=settings(c)['widgets']
        for f in c.execute('SELECT * FROM feeds WHERE enabled AND until<=? AND next<=? ORDER BY attempt',(now,now)):
            rates=[w.get('interval',30) for w in widgets if (
                not w.get('feeds') and not w.get('folders') or f['id'] in w.get('feeds',[])
                or any((f['folder']+'/').startswith(folder+'/') for folder in w.get('folders',[])))]
            minutes=min((r for r in rates if r in INTERVALS and r),default=0) if rates else f['interval']
            if (not f['attempt'] or minutes and now-f['updated']>=minutes*60) and f['interval']:
                enqueue(path,[f['id']])


def start(paths):
    def worker():
        while True:
            for path in paths():
                try:
                    if path.exists():
                        due(path)
                except Exception:
                    print('Actualisation RSS différée : base indisponible',flush=True)
            time.sleep(60)
    threading.Thread(target=worker,daemon=True).start()
