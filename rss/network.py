"""HTTP sans proxy, cookies ni authentification. Chaque connexion utilise une IP validée."""
import http.client
import ipaddress
import re
import socket
import threading
import time
from urllib.parse import urljoin, urlsplit, urlunsplit, quote
from enhancements import download_context

SLOTS = threading.BoundedSemaphore(4)
LIMIT = 5_000_000


def address(raw):
    ip = ipaddress.ip_address(raw)
    if ip.version == 4 and ip in ipaddress.ip_network('192.0.0.0/24'):
        raise ValueError('Adresse réseau interdite')
    if ip.version == 6:
        if ip.ipv4_mapped or ip.sixtofour or ip.teredo or ip not in ipaddress.ip_network('2000::/3'):
            raise ValueError('Adresse réseau interdite')
    if not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback or ip.is_link_local:
        raise ValueError('Adresse réseau interdite')
    return raw


def clean(raw, base=''):
    if not isinstance(raw, str) or not raw.strip() or len(raw)>4096 or re.search(r'[\x00-\x1f\\]',raw):
        raise ValueError('URL invalide')
    parts = urlsplit(urljoin(base,raw.strip()))
    host = (parts.hostname or '').encode('idna').decode().lower().rstrip('.')
    if parts.scheme not in ('http','https') or not host or parts.username is not None or '%' in host:
        raise ValueError('Adresse HTTP(S) publique attendue')
    if host.endswith(('.local','.localhost','.internal')) or host=='localhost':
        raise ValueError('Hôte local interdit')
    if ':' in host or re.fullmatch(r'[\d.]+',host):
        address(host)
    elif not re.fullmatch('[a-z0-9.-]+',host) or '.' not in host:
        raise ValueError('Nom de domaine invalide')
    netloc = '['+host+']' if ':' in host else host
    if parts.port is not None and parts.port != (443 if parts.scheme=='https' else 80):
        netloc += ':'+str(parts.port)
    return urlunsplit((parts.scheme,netloc,quote(parts.path or '/',safe="/%:@!$&'()*+,;=-._~"),
                       quote(parts.query,safe="/?%:@!$&'()*+,;=-._~"),''))


def link(raw, base=''):
    try:
        return clean(raw,base)
    except (ValueError,UnicodeError):
        return ''


def download(raw, validators=None, limit=LIMIT):
    url = clean(raw)
    deadline = time.monotonic()+25
    with SLOTS:
        for _ in range(5):
            p = urlsplit(url)
            secure = p.scheme=='https'
            port = p.port or (443 if secure else 80)
            ips = [address(r[4][0]) for r in socket.getaddrinfo(p.hostname,port,type=socket.SOCK_STREAM)]
            ips.sort(key=lambda ip: ':' in ip)
            if not ips or time.monotonic()>deadline:
                raise TimeoutError('Délai dépassé')
            conn = (http.client.HTTPSConnection(p.hostname,port,timeout=8,context=download_context())
                    if secure else http.client.HTTPConnection(p.hostname,port,timeout=8))
            # Conserver le nom d’origine pour Host, SNI et la validation TLS.
            conn._create_connection = lambda *a, **kw: socket.create_connection((ips[0],port),timeout=8)
            headers={'User-Agent':'KiDashly/2.0 (RSS)','Accept-Encoding':'identity'}
            if validators and url==validators.get('final'):
                for name,key in [('If-None-Match','etag'),('If-Modified-Since','modified')]:
                    if validators.get(key):
                        headers[name]=validators[key]
            try:
                conn.request('GET',urlunsplit(('', '',p.path,p.query,'')),headers=headers)
                r=conn.getresponse()
                if r.status in (301,302,303,307,308):
                    url=clean(r.getheader('Location'),url)
                    continue
                meta=dict(final=url,etag=r.getheader('ETag',''),modified=r.getheader('Last-Modified',''),
                          cache=r.getheader('Cache-Control',''),expires=r.getheader('Expires',''),
                          mime=r.headers.get_content_type())
                if r.status==304:
                    return None,meta
                if r.status!=200:
                    raise ValueError('Serveur distant : HTTP '+str(r.status))
                if int(r.getheader('Content-Length','0'))>limit:
                    raise ValueError('Réponse trop volumineuse')
                body=bytearray()
                while len(body)<=limit:
                    if time.monotonic()>deadline:
                        raise TimeoutError('Délai dépassé')
                    part=r.read1(min(65536,limit+1-len(body)))
                    if not part:
                        return bytes(body),meta
                    body.extend(part)
                raise ValueError('Réponse trop volumineuse')
            finally:
                conn.close()
    raise ValueError('Trop de redirections')
