from xml.etree import ElementTree as ET
from .parser import xml
from .network import clean


def decode(raw):
    root=xml(raw.encode())
    if root.tag!='opml' or root.find('body') is None:
        raise ValueError('Fichier OPML attendu')
    def walk(node,folder='',depth=0):
        if depth>20:
            raise ValueError('Trop de sous-dossiers')
        for child in node.findall('outline'):
            title=(child.get('text') or child.get('title') or '').strip()
            url=child.get('xmlUrl') or child.get('xmlurl')
            if url:
                yield dict(url=clean(url),name=title or url,folder=folder)
            else:
                yield from walk(child,(folder+'/'+title).strip('/'),depth+1)
    return list(walk(root.find('body')))


def encode(feeds):
    root=ET.Element('opml',version='2.0')
    nodes={'':ET.SubElement(root,'body')}
    for feed in feeds:
        path=''
        for folder in filter(None,feed['folder'].split('/')):
            parent=nodes[path]
            path+='/'+folder
            if path not in nodes:
                nodes[path]=ET.SubElement(parent,'outline',text=folder)
        ET.SubElement(nodes[path],'outline',type='rss',text=feed['name'],xmlUrl=feed['url'])
    return ET.tostring(root,encoding='unicode')
