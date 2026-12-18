import hashlib
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs
import google_agenda as google


class AgendaTest(unittest.TestCase):
    def test_oauth_and_events(self):
        storage = {}
        def vault(account, value=None):
            if value is not None:
                storage[account] = value
            return storage.get(account, {})

        with tempfile.TemporaryDirectory() as folder, patch.object(google, 'keychain', vault), patch.object(google, 'request') as remote:
            agenda = google.Agenda(Path(folder))
            auth = agenda.handle('connect', {'client':dict(client_id='test.apps.googleusercontent.com',client_secret='dummy')})
            query = parse_qs(urlsplit(auth['url']).query)
            self.assertNotIn('client_secret', query)
            callback = query['redirect_uri'][0]
            with self.assertRaises(google.urllib.error.HTTPError):
                urllib.request.urlopen(callback+'?state=no&code=no', timeout=3)
            remote.assert_not_called()
            remote.return_value = dict(refresh_token='fake',scope=google.SCOPES)
            with urllib.request.urlopen(callback+'?state='+query['state'][0]+'&code=test',timeout=3) as response:
                self.assertEqual(response.status,200)
            verifier = remote.call_args[0][1]['code_verifier']
            digest = hashlib.sha256(verifier.encode()).digest()
            self.assertEqual(google.base64.urlsafe_b64encode(digest).decode().rstrip('='),query['code_challenge'][0])
            self.assertTrue(agenda.handle('status',{})['connected'])
            remote.side_effect = [
                dict(access_token='access',expires_in=3600),
                dict(items=[dict(id='family',summary='Famille')],nextPageToken='next'),
                dict(items=[dict(id='work',summary='Travail')]),
                dict(items=[dict(summary='Test',start={'date':'2026-12-01'},end={'date':'2026-12-03'})]),
                dict(items=[])]
            self.assertEqual(len(agenda.handle('list',{})['items']),2)
            events = agenda.handle('events', dict(ids=['family','work'],start='2026-12-01T00:00:00Z',end='2026-12-31T00:00:00Z'))
            self.assertEqual(events['items'][0]['title'],'Test')
            self.assertNotIn('access',str(events))
            agenda.handle('disconnect',{})
            self.assertFalse(agenda.handle('status',{})['connected'])
