import re
from .database import change


def matches(article, rule):
    def check(condition):
        key=condition['field']
        value=condition.get('value','').strip().casefold()
        if key=='image':
            return bool(article['image'])
        if key=='video':
            return (article['kind'] or '').startswith('video') or 'youtube.com/' in article['url']
        if not value:
            return False
        if key=='regex':
            # Sous-ensemble sans répétitions, groupes, références ni assertions.
            if len(value)>100 or re.search(r'[\\+*?{}()\[\]]',value):
                raise ValueError('Expression limitée aux littéraux, . | ^ et $')
            return bool(re.search(value,article['title'].casefold()))
        if key=='exclude':
            return value not in article['title'].casefold()
        return value in article[key].casefold()
    checks=[check(x) for x in rule['conditions']]
    return bool(checks) and (any(checks) if rule.get('any') else all(checks))


def apply(c,article,config):
    values={}
    tags=[]
    notify=False
    for rule in config['rules']:
        if rule.get('enabled') and matches(article,rule):
            for action in rule['actions']:
                key=action['key']
                if key=='notify':
                    notify=True
                elif key in ('tags','collection'):
                    tags.append(('📂 ' if key=='collection' else '')+action['value'].strip())
                elif key=='color':
                    values['color']=action['value']
                elif key in ('star','later','hidden','seen'):
                    values[key]=1
    if tags:
        values['tags']=','.join(dict.fromkeys(tags))
    if values:
        change(c,[article['id']],values)
    return notify
