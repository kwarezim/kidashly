"""Google Calendar en lecture seule. Pas de jetons dans les données KiDashly."""
import base64
import ctypes as ct
import hashlib
import json
import secrets
import threading
import time
import urllib.error
import urllib.parse as url
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime
from enhancements import download_context

SCOPES = ' '.join('https://www.googleapis.com/auth/calendar.' + s
                  for s in ('calendarlist.readonly', 'events.readonly'))
TOKEN = 'https://oauth2.googleapis.com/token'
API = 'https://www.googleapis.com/calendar/v3/'


def keychain(account, value=None):
    """Lire, remplacer ou effacer une entrée générique du trousseau de session."""
    sec = ct.CDLL('/System/Library/Frameworks/Security.framework/Security')
    cf = ct.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
    service = b'local.kidashly.google'
    name = account.encode()
    args = (None, len(service), service, len(name), name)
    ptr, length, item = ct.c_void_p(), ct.c_uint32(), ct.c_void_p()
    status = sec.SecKeychainFindGenericPassword(*args, ct.byref(length), ct.byref(ptr), ct.byref(item))
    if status not in (0, -25300):
        raise ValueError('Accès au trousseau refusé ou verrouillé.')
    try:
        if value is None:
            return json.loads(ct.string_at(ptr, length.value)) if item else {}
        if value:
            raw = json.dumps(value).encode()
            status = (sec.SecKeychainItemModifyAttributesAndData(item, None, len(raw), raw)
                      if item else sec.SecKeychainAddGenericPassword(*args, len(raw), raw, None))
        elif item:
            status = sec.SecKeychainItemDelete(item)
        if status not in (0, -25300):
            raise ValueError('Impossible de modifier le trousseau macOS.')
    finally:
        if ptr:
            sec.SecKeychainItemFreeContent(None, ptr)
        if item:
            cf.CFRelease(item)


def request(endpoint, fields, token=None):
    data = url.urlencode(fields).encode()
    if token:
        req = urllib.request.Request(endpoint+'?'+data.decode(), headers={'Authorization':'Bearer '+token})
    else:
        req = urllib.request.Request(endpoint, data=data)
    try:
        with urllib.request.urlopen(req, context=download_context(), timeout=15) as result:
            return json.load(result)
    except urllib.error.HTTPError as error:
        if error.code == 403:
            raise ValueError('Accès refusé : vérifie les autorisations et l’activation de Google Calendar API.')
        if error.code == 404:
            raise ValueError('Agenda inaccessible : vérifie la sélection dans les réglages.')
        if error.code in (400, 401):
            raise ValueError('Autorisation Google invalide ou expirée. Reconnecte le compte.')
        raise ValueError('Google Agenda indisponible (HTTP %s).' % error.code)
    except OSError:
        raise ValueError('Connexion à Google impossible. Vérifie le réseau.')


class Agenda:
    def __init__(self, folder):
        self.account = hashlib.sha256(str(folder.resolve()).encode()).hexdigest()
        self.lock = threading.RLock()
        self.pending = None
        self.error = ''
        self.token = ''
        self.expires = 0

    def authorize(self, client):
        if not isinstance(client, dict) or not str(client.get('client_id','')).endswith('.apps.googleusercontent.com') or not client.get('client_secret'):
            raise ValueError('Choisis le JSON OAuth Google de type Application de bureau.')
        credentials = {k:client[k] for k in ('client_id','client_secret')}
        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(48)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
        agenda = self

        class Callback(BaseHTTPRequestHandler):
            timeout = 5

            def log_message(self, *args):
                pass  # Ne jamais journaliser le code reçu.

            def do_GET(handler):
                parsed = url.urlsplit(handler.path)
                q = url.parse_qs(parsed.query)
                if parsed.path != '/' or not secrets.compare_digest(q.get('state',[''])[0].encode(), state.encode()):
                    handler.send_error(400)
                    return
                with agenda.lock:
                    if agenda.pending != state:
                        handler.send_error(410)
                        return
                    agenda.pending = None
                    try:
                        if not q.get('code'):
                            raise ValueError('Connexion annulée ou refusée.')
                        result = request(TOKEN, dict(credentials, code=q['code'][0], redirect_uri=redirect,
                                                     code_verifier=verifier, grant_type='authorization_code'))
                        if not result.get('refresh_token') or not set(SCOPES.split()) <= set(result.get('scope','').split()):
                            raise ValueError('Accorde les deux autorisations de lecture demandées.')
                        keychain(agenda.account, dict(credentials, refresh_token=result['refresh_token']))
                        agenda.token = ''
                    except Exception as exc:
                        agenda.error = str(exc) if isinstance(exc, ValueError) else 'Échec de la connexion Google.'
                handler.send_response(200)
                handler.send_header('Content-Type','text/plain; charset=utf-8')
                handler.send_header('Cache-Control','no-store')
                handler.end_headers()
                handler.wfile.write((agenda.error or 'Connexion réussie. Retourne dans KiDashly.').encode())

        listener = HTTPServer(('127.0.0.1',0), Callback)
        redirect = 'http://127.0.0.1:%d/' % listener.server_port
        self.pending, self.error = state, ''

        def listen():
            end = time.monotonic()+300
            with listener:
                listener.timeout = 1
                while self.pending == state and time.monotonic() < end:
                    listener.handle_request()
            with self.lock:
                if self.pending == state:
                    self.pending, self.error = None, 'Connexion expirée. Réessaie.'

        threading.Thread(target=listen, daemon=True).start()
        return {'url':'https://accounts.google.com/o/oauth2/v2/auth?'+url.urlencode(dict(
            client_id=credentials['client_id'], redirect_uri=redirect, scope=SCOPES,
            response_type='code', state=state, access_type='offline', prompt='select_account consent',
            code_challenge=challenge, code_challenge_method='S256'))}

    def pages(self, path, **params):
        while True:
            page = request(API+path, params, self.token)
            yield from page.get('items',[])
            if not page.get('nextPageToken'):
                break
            params['pageToken'] = page['nextPageToken']

    def handle(self, action, data):
        with self.lock:
            if action == 'cancel':
                self.pending, self.error = None, ''
                return {}
            if action == 'disconnect':
                keychain(self.account, {})
                self.token, self.pending, self.error = '', None, ''
                return {}
            if action == 'status' and self.pending:
                return {'pending':True}
            config = keychain(self.account)
            if action == 'connect':
                return self.authorize(data.get('client') or config)
            if action == 'status':
                return {'connected':bool(config),'message':self.error}
            if not config:
                raise ValueError('Connecte Google Agenda depuis l’éditeur.')
            if not self.token or time.monotonic() >= self.expires:
                auth = request(TOKEN, dict(config, grant_type='refresh_token'))
                self.token = auth['access_token']
                self.expires = time.monotonic()+int(auth['expires_in'])-60
            if action == 'list':
                return {'items':[{'id':c['id'],'name':c.get('summaryOverride') or c.get('summary',c['id'])}
                    for c in self.pages('users/me/calendarList', minAccessRole='reader', maxResults=250)]}
            if action != 'events':
                raise ValueError('Commande inconnue')
            start,end = [datetime.fromisoformat(data[k].replace('Z','+00:00')) for k in ('start','end')]
            if not start.tzinfo or not end.tzinfo or not 0 < (end-start).total_seconds() <= 43*86400:
                raise ValueError('Période invalide')
            events = []
            for index, cal in enumerate(dict.fromkeys(data['ids'])):
                path = 'calendars/'+url.quote(cal,safe='')+'/events'
                for event in self.pages(path, timeMin=start.isoformat(), timeMax=end.isoformat(),
                                        singleEvents='true', orderBy='startTime', maxResults=2500,
                                        fields='nextPageToken,items(summary,start,end,status)'):
                    if event.get('status') != 'cancelled':
                        events.append(dict(calendar=index,title=event.get('summary') or 'Occupé',
                                           start=event['start'],end=event['end']))
            return {'items':events}
