"""Build the isolated guide directory and one-line listing hook. Python 3.8+."""
from pathlib import Path
from html import escape
import hashlib
import json
import re
from articles import ARTICLES

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / 'public'
BASE = 'https://modxnet.com'
GUIDES = '/game-guides/'
DAY = '2026-12-23'
REF = json.loads((HERE / 'references.json').read_text(encoding='utf-8'))
GROUPS = {
    'Driving': 'Racing and driving games',
    'Trucking': 'Truck simulators and off-road driving',
    'Action': 'Open worlds and parkour',
    'Setup': 'Set up a phone for streaming'
}
HOME_TITLE = 'Game Guides'
HUB_TITLE = 'Which games can you play on your phone?'
HUB_DESC = 'Compare 13 games on Android and iPhone. Find official mobile editions, check cloud access or stream from your own computer or console.'
MARK = '<!doctype html><!-- mx-guides-v3 -->'

def url(slug):
    return GUIDES + (slug + '/' if slug else '')

def link(href, name, cls=''):
    c = ' class="' + escape(cls) + '"' if cls else ''
    return '<a href="' + escape(href) + '"' + c + '>' + escape(name) + '</a>'

def see(slug):
    return link(url(slug), ARTICLES[slug]['label'])

def section(title, parts, sources):
    result = '<section><h2>' + escape(title) + '</h2>'
    steps = False
    for part in parts:
        if re.match(r'^\d+\. ', part):
            if not steps:
                result += '<ol>'
                steps = True
            result += '<li>' + escape(part.split('. ', 1)[1]) + '</li>'
        else:
            if steps:
                result += '</ol>'
                steps = False
            result += '<p>' + escape(part) + '</p>'
    if steps:
        result += '</ol>'
    if sources:
        result += '<div class="ref">' + ''.join(link(REF['sources'][s][1], REF['sources'][s][0]) for s in sources) + '</div>'
    return result + '</section>'

def layout(slug, title, desc, main):
    canonical = BASE + url(slug)
    crumbs = [('Home','/'), (HOME_TITLE, GUIDES)]
    if slug:
        crumbs.append((ARTICLES[slug]['label'],url(slug)))
    trail = '<i aria-hidden="true">/</i>'.join(link(href,name) if i<len(crumbs)-1 else
        '<span aria-current="page">' + escape(name) + '</span>' for i,(name,href) in enumerate(crumbs))
    crumbs_ld = {'@type':'BreadcrumbList','@id':canonical+'#breadcrumb','itemListElement':[
        {'@type':'ListItem','position':i+1,'name':name,'item':BASE+href} for i,(name,href) in enumerate(crumbs)]}
    page = {'@type':'WebPage' if slug else 'CollectionPage','@id':canonical+'#webpage','url':canonical,
        'name':title,'description':desc,'inLanguage':'en','breadcrumb':{'@id':crumbs_ld['@id']},
        'isPartOf':{'@id':BASE+'/#website'}}
    if slug:
        entity = {'@type':'Article','@id':canonical+'#article','headline':title,'inLanguage':'en',
            'mainEntityOfPage':{'@id':page['@id']},'dateModified':DAY,'description':desc,
            'author':{'@type':'Organization','name':'ModXNet','url':BASE+'/'},
            'articleSection':GROUPS[ARTICLES[slug]['group']]}
    else:
        order = [(k,v) for group in GROUPS for k,v in ARTICLES.items() if v['group']==group]
        entity = {'@type':'ItemList','@id':canonical+'#guide-list','numberOfItems':len(order),
            'itemListElement':[{'@type':'ListItem','position':i,'url':BASE+url(k),'name':v['label']}
                for i,(k,v) in enumerate(order,1)]}
    page['mainEntity']={'@id':entity['@id']}
    schema = json.dumps({'@context':'https://schema.org','@graph':[page,crumbs_ld,entity]},
                        ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    return f'''{MARK}
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title if slug else 'Mobile Game Guides for Android and iPhone')} | ModXNet</title>
<meta name="description" content="{escape(desc)}"><link rel="canonical" href="{canonical}">
<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}">
<meta property="og:url" content="{canonical}"><meta property="og:type" content="{'article' if slug else 'website'}">
<meta name="theme-color" content="#0d1219"><meta name="referrer" content="strict-origin-when-cross-origin">
<link rel="stylesheet" href="{GUIDES}guide.css">
<script type="application/ld+json">{schema}</script></head>
<body><header><div class="wrap"><a class="brand" href="/">ModX<span>Net</span></a>
<nav class="navline" aria-label="Main">{link('/all-games','All Games')}{link(GUIDES,HOME_TITLE)}</nav></div></header>
<main class="wrap"><nav class="crumbs" aria-label="Breadcrumb">{trail}</nav>
{main}</main>
<footer><div class="wrap"><span>ModXNet · Independent game guides</span><nav class="navline" aria-label="Footer">{link('/','Home')}{link('/all-games','All Games')}{link(GUIDES,HOME_TITLE)}</nav></div></footer>
</body></html>
'''

def hub():
    out = f'''<div class="hero"><span class="label">Game Guides / 13 games</span><h1>{HUB_TITLE}</h1>
<p class="lede">Start with the hardware you have. A mobile edition runs on your phone. Remote play uses your own computer or console. Cloud gaming uses a server and a supported account.</p>
<nav aria-label="Guide topics" class="jump">''' + ''.join(link('#'+g.lower(),t) for g,t in [('Driving','Driving'),('Trucking','Trucking'),('Action','Action and parkour'),('Setup','Setup guides')]) + '''</nav></div>
<div class="choices">
<div><h3>Just a phone</h3><p>Check the publisher’s store listing for a native version. MudRunner has mobile listings. For a cloud session, confirm the game and service are available in your country.</p></div>
<div><h3>A gaming PC</h3><p>Launch the game on your computer first. If it runs well there, Steam Link can carry the picture and controls across your network.</p></div>
<div><h3>A PS4 or PS5</h3><p>For compatible games, pair your phone using PS Remote Play. Check the account, controls and rest mode before leaving home.</p></div>
</div>'''
    for i,(group,name) in enumerate(GROUPS.items(),1):
        out += f'<section id="{group.lower()}" class="collection"><span class="label">0{i} / {group}</span><h2>{escape(name)}</h2><div class="cards">'
        for k,v in ARTICLES.items():
            if v['group']!=group:
                continue
            out += '<div class="card"><h3>'+see(k)+'</h3><p>'+escape(v['description'])+'</p></div>'
        out += '</div></section>'
    out += '<p class="byline">Sources checked on 23 December 2026. Store availability and streaming access can change by region and account.</p>'
    return layout('', HUB_TITLE, HUB_DESC, out)

def guide(slug, page):
    out = '<div class="article-layout"><article><span class="label">'+escape(GROUPS[page['group']])+'</span>'
    out += '<h1>'+escape(page['title'])+'</h1><p class="lede">'+escape(page['answer'])+'</p>'
    out += '<p class="byline">By ModXNet · Sources checked on <time datetime="'+DAY+'">23 December 2026</time></p>'
    out += '\n'.join(section(*s) for s in page['sections']) + '</article><aside>'
    if page['games']:
        out += '<nav aria-label="Game catalog"><span class="type">In the catalog</span>'
        for i in page['games']:
            label,href=REF['catalog'][i]
            out += link(href,label)
        out += '</nav>'
    out += '<nav aria-label="Related guides"><span class="type">Related guides</span>'
    out += ''.join(see(dest) for dest in page['related']) + '</nav></aside></div>'
    return layout(slug,page['title'],page['description'],out)

def files():
    yield 'index.html',hub()
    for slug,page in ARTICLES.items():
        if not re.fullmatch('[a-z0-9-]+',slug):
            raise ValueError(slug)
        yield slug+'/index.html',guide(slug,page)
    yield 'guide.css','/* mx-guides-v3 */\n'+(HERE/'guide.css').read_text(encoding='utf-8')
    urls = ''.join('<url><loc>'+BASE+url(k)+'</loc></url>\n' for k in ['',*ARTICLES])
    yield 'sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<!-- mx-guides-v3 -->\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+urls+'</urlset>\n'

def hook():
    before = (HERE.parent/'catalog-hook.html').read_text(encoding='utf-8')
    insert = ' '.join(x.strip() for x in (HERE/'entry.js').read_text(encoding='utf-8').splitlines() if not x.strip().startswith('//'))
    if '//' in insert.replace('https://','') or '</script' in insert.lower():
        raise ValueError('Unexpected entry code')
    return before.replace('id="mx-catalog-links-v2"','id="mx-catalog-links-v3"',1).replace('</script>', ' '+insert+'</script>',1)

def build():
    generated = dict(files())
    for rel,page in generated.items():
        p=OUTPUT/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(page.encode())
    (HERE/'catalog-hook-v3.html').write_bytes(hook().encode())
    hashes = {k:hashlib.sha256(v.encode()).hexdigest() for k,v in generated.items()}
    (HERE/'manifest.json').write_text(json.dumps(hashes,sort_keys=True,indent=2)+'\n',encoding='utf-8')

if __name__ == '__main__':
    build()
