import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from rss import service, parser, network, subscriptions, scheduler, opml, database

URL='https://example.org/rss'
RAW=b"""<rss><channel><title>Le &amp; Monde</title><item><title>Apple ChatGPT</title>
<link>https://example.org/test</link><guid>abc</guid><pubDate>bad</pubDate>
<description><![CDATA[<script>evil()</script><a href="javascript:evil()">texte</a>]]></description>
</item></channel></rss>"""
META=dict(final=URL,etag='test',modified='date',cache='',expires='',mime='application/xml')


class RSSTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.path=self.root/'rss.sqlite3'

    def api(self,action,**kw):
        return service.handle(self.root,action,kw)

    @patch('rss.network.http.client.HTTPConnection')
    @patch('rss.network.socket.getaddrinfo')
    def test_redirect_private(self,dns,http):
        dns.side_effect=lambda host,*args,**kwargs:[(0,0,0,'',('8.8.8.8' if host=='example.org' else '127.0.0.1',80))]
        response=http.return_value.getresponse.return_value
        response.status=302
        response.getheader.return_value='http://internal.example.org/'
        with self.assertRaises(ValueError):
            network.download('http://example.org/rss')
        http.assert_called_once()

    def test_formats(self):
        feed=parser.parse(RAW,URL)
        self.assertEqual(feed['name'],'Le & Monde')
        self.assertEqual(feed['items'][0]['published'],0)
        self.assertEqual(feed['items'][0]['body'],'texte')
        self.assertEqual(feed['items'][0]['links'],[])
        atom=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>T</title><link href="/a"/></entry></feed>'
        self.assertEqual(parser.parse(atom,URL)['items'][0]['url'],'https://example.org/a')
        raw=b'{"version":"https://jsonfeed.org/version/1.1","items":[{"id":"one","title":"A"}]}'
        self.assertEqual(parser.parse(raw,URL)['items'][0]['guid'],'one')
        for bad in (b'bad',b'<html/>',b'<!DOCTYPE rss><rss/>',b'x'*5000001):
            with self.assertRaises(ValueError):
                parser.parse(bad,URL)

    def test_network(self):
        for url in ('file:///etc/hosts','http://localhost','http://127.0.0.1','http://[::1]','http://169.254.169.254'):
            with self.assertRaises(ValueError):
                network.clean(url)
        with patch('socket.getaddrinfo',return_value=[(0,0,0,'',('10.0.0.2',80))]):
            with self.assertRaises(ValueError):
                network.download(URL)

    @patch.object(scheduler,'enqueue')
    def test_storage(self,queue):
        self.api('setting',key='rules',value=[dict(enabled=True,conditions=[dict(field='title',value='apple')],actions=[dict(key='star')])])
        ident=self.api('subscribe',url=URL)['id']
        with self.assertRaises(ValueError):
            self.api('subscribe',url=URL)
        with patch.object(network,'download',return_value=(RAW,META)):
            subscriptions.refresh(self.path,ident)
            subscriptions.refresh(self.path,ident)
        self.assertEqual(self.api('info')['feeds'][0]['error'],'')
        self.assertEqual(self.api('query')['total'],1)
        item=self.api('query',query='("ChatGPT" OR "Claude") AND "Apple" NOT "publicité"')['items'][0]
        self.assertTrue(item['star'])
        self.api('state',ids=[item['id']],values=dict(seen=1))
        self.assertEqual(self.api('query',feeds=[ident],unread=True)['total'],0)
        self.api('backup')
        self.api('state',ids=[item['id']],values=dict(seen=0))
        self.api('restore')
        self.assertEqual(self.api('query')['unread'],0)
        self.assertEqual(opml.decode(self.api('opml')['text'])[0]['url'],URL)
        with patch.object(network,'download',side_effect=TimeoutError()):
            subscriptions.refresh(self.path,ident)
        self.assertEqual(self.api('info')['feeds'][0]['errors'],1)
        with database.db(self.path) as c:
            c.execute('UPDATE articles SET published=1')
            database.cleanup(c)
        self.assertEqual(self.api('query')['total'],1)
        self.api('state',ids=[item['id']],values=dict(star=0))
        self.api('setting',key='days',value=7)
        self.assertEqual(self.api('query')['total'],0)
