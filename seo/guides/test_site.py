"""Offline checks with synthetic HTML and HTTPS responses. Requires lxml for markup tests."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
from lxml import etree, html

import build
sys.path.insert(0,str(build.HERE.parent))
import deploy

FILES = {rel:body.encode() for rel,body in build.files()}
PAGES = {'/game-guides/' + name[:-10]: html.fromstring(content, parser=html.HTMLParser(encoding='utf8'))
         for name,content in FILES.items() if name.endswith('index.html')}

class Pages(unittest.TestCase):
    def test_reproducible(self):
        manifest=json.loads((build.HERE/'manifest.json').read_bytes())
        self.assertEqual(manifest,{k:hashlib.sha256(data).hexdigest() for k,data in FILES.items()})
        self.assertEqual(FILES,{str(p.relative_to(build.OUTPUT)):p.read_bytes() for p in build.OUTPUT.rglob('*') if p.is_file()})
        self.assertEqual((build.HERE/'catalog-hook-v3.html').read_bytes(),build.hook().encode())
        self.assertEqual(len(PAGES),14)

    def test_markup_and_canonicals(self):
        for target,doc in PAGES.items():
            self.assertEqual(doc.xpath('//link[@rel="canonical"]/@href'),[build.BASE+target])
            self.assertEqual(doc.xpath('//link[@rel="stylesheet"]/@href'),['/game-guides/guide.css'])
            self.assertEqual(len(doc.xpath('//h1')),1)
            self.assertEqual(doc.xpath('//html/@lang'),['en'])
            self.assertFalse(doc.xpath('//button|//form|//iframe|//script[@src]|//img|//a//a|//*[@onclick]'))
            self.assertEqual(doc.xpath('//script/@type'),['application/ld+json'])
            self.assertEqual(len(set(doc.xpath('//@id'))),len(doc.xpath('//@id')))
            self.assertGreater(len(doc.xpath('//main')[0].text_content().split()),240)
        for xpath in ['//title/text()','//h1/text()','//meta[@name="description"]/@content']:
            self.assertEqual(len({doc.xpath(xpath)[0] for doc in PAGES.values()}),len(PAGES))

    def test_json_ld_matches_content_and_breadcrumbs(self):
        for target,doc in PAGES.items():
            page,crumbs,entity=json.loads(doc.xpath('//script/text()')[0])['@graph']
            self.assertEqual(page['mainEntity']['@id'],entity['@id'])
            self.assertEqual(page['url'],build.BASE+target)
            self.assertEqual(page['name'],doc.xpath('//main//h1/text()')[0])
            self.assertEqual(page['description'],doc.xpath('//meta[@name="description"]/@content')[0])
            trail=doc.xpath('//nav[@aria-label="Breadcrumb"]/a/text()|//nav[@aria-label="Breadcrumb"]/span/text()')
            self.assertEqual(trail,[v['name'] for v in crumbs['itemListElement']])
            self.assertEqual(crumbs['itemListElement'][-1]['item'],build.BASE+target)
            if target==build.GUIDES:
                self.assertEqual(entity['numberOfItems'],13)
                self.assertEqual([(r['name'],r['url']) for r in entity['itemListElement']],
                    [(el.text,build.BASE+el.get('href')) for el in doc.xpath('//div[@class="card"]/h3/a')])
            else:
                self.assertEqual(entity['headline'],page['name'])
                self.assertEqual(entity['dateModified'],doc.xpath('//time/@datetime')[0])
                self.assertTrue(doc.xpath('//article//a[@href]'))

    def test_internal_graph(self):
        seen=set()
        catalog={path for label,path in build.REF['catalog']}
        refs={href for label,href in build.REF['sources'].values()}
        hub=PAGES[build.GUIDES]
        self.assertEqual(set(hub.xpath('//div[@class="card"]/h3/a/@href')), set(PAGES)-{build.GUIDES})
        for target,doc in PAGES.items():
            self.assertNotIn(target,doc.xpath('//aside//a/@href'))
            if target!=build.GUIDES:
                self.assertGreaterEqual(len(doc.xpath('//aside//a[starts-with(@href,"/game-guides/")]')),3)
            for el in doc.xpath('//a'):
                path=el.get('href')
                self.assertTrue(el.text_content().strip())
                if path.startswith('#'):
                    self.assertTrue(doc.xpath('//*[@id=$name]', name=path[1:]))
                elif path.startswith('https://'):
                    self.assertIn(path,refs)
                    self.assertFalse(urlsplit(path).username)
                else:
                    self.assertIn(path,set(PAGES)|catalog|{'/','/all-games'})
                    if path in catalog:
                        seen.add(path)
        self.assertEqual(seen,catalog)
        self.assertEqual(len(seen),13)

    def test_sitemap(self):
        urls=etree.fromstring(FILES['sitemap.xml']).xpath('//*[local-name()="loc"]/text()')
        self.assertEqual(len(urls),14)
        self.assertEqual(set(urls),{build.BASE+p for p in PAGES})

class FakeConnection:
    calls=[]
    status=200
    override=None
    def __init__(self,host,timeout):
        if host!='modxnet.com': raise AssertionError
        self.headers=Message()
    def request(self,method,path,headers):
        if method!='GET' or not path.startswith(build.GUIDES): raise AssertionError
        type(self).calls.append(path)
        key=path[len(build.GUIDES):]+('index.html' if path.endswith('/') else '')
        self.data=FILES[key] if self.override is None else self.override
        self.headers['Content-Type']=deploy.MEDIA[key.split('.')[-1]][0]
        self.i=0
    def getresponse(self):return self
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self,n):
        if n!=1: raise AssertionError
        self.i+=1
        return self.data[self.i-1:self.i]
    def close(self):pass

class Delivery(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.v2=(build.HERE.parent/'catalog-hook.html').read_bytes()
        self.v3=build.hook().encode()
        self.targets={}
        self.old={}
        for name in deploy.TARGETS:
            original=b'<!doctype html><body>'+b'\xff'*2000+b'</body>\n</html>\n'
            self.targets[name]=(len(original),'test')
            self.old[name]=original.replace(b'</body>',self.v2+b'</body>')
            (self.root/name).write_bytes(self.old[name])
        def git(*args):
            if args[0]=='cat-file':
                path=args[2].split(':seo/')[1]
                return (build.HERE.parent/path).read_bytes()
            if args[0]=='ls-files': return b''
            if args[0]=='rev-parse': return b'test\n'
            raise AssertionError(args[0])
        for p in [patch.object(deploy,'git',side_effect=git),patch.object(deploy,'TARGETS',self.targets),
                  patch.object(deploy.http.client,'HTTPSConnection',FakeConnection), patch.object(deploy.time,'sleep')]:
            p.start()
            self.addCleanup(p.stop)
        FakeConnection.calls=[]
        FakeConnection.status=200
        FakeConnection.override=None
        self.folder=self.root/'game-guides'
    def run_guide(self,action='guides'):
        deploy.guide_release(self.root,'0'*40,action)
    def old_pages(self):
        for name,data in self.old.items():
            self.assertEqual((self.root/name).read_bytes(),data)

    def test_edge_link_only(self):
        with patch.object(deploy,'publish_files',side_effect=AssertionError), \
             patch.object(deploy,'retire',side_effect=AssertionError), \
             patch.object(deploy,'owned_site',side_effect=AssertionError):
            self.run_guide('link-guides')
            self.assertFalse(self.folder.exists())
            self.assertEqual(set(FakeConnection.calls),set(PAGES)|{build.GUIDES+'guide.css',build.GUIDES+'sitemap.xml'})
            self.assertEqual(len(FakeConnection.calls),16)
            self.run_guide('link-guides')
            for name,data in self.old.items():
                self.assertEqual((self.root/name).read_bytes(),data.replace(self.v2,self.v3))
            FakeConnection.status=404
            self.run_guide('unlink-guides')
            self.assertEqual(len(FakeConnection.calls),32)
            self.assertFalse(self.folder.exists())
            self.old_pages()

    def test_missing_redirect_or_mismatched_asset_blocks_entry(self):
        for status in (404, 301, 503):
            FakeConnection.status=status
            with self.assertRaises(ValueError):
                self.run_guide('link-guides')
            self.assertFalse(self.folder.exists())
            self.old_pages()
        FakeConnection.status=200
        for name,wrong in [('steam-link/index.html',FILES['index.html']),
                           ('guide.css',FILES['guide.css']+b' '),
                           ('sitemap.xml',FILES['sitemap.xml'].replace(b'beamng',b'other'))]:
            with patch.dict(FILES,{name:wrong}):
                with self.assertRaises(ValueError):
                    self.run_guide('link-guides')
            self.old_pages()

    def test_edited_vps_never_overwritten_by_edge_install(self):
        after=self.root/'index.html'
        other=after.read_bytes().replace(b'mx-catalog',b'mz-catalog')
        after.write_bytes(other)
        with self.assertRaises(ValueError):
            self.run_guide('link-guides')
        self.assertEqual(after.read_bytes(),other)
        self.assertEqual((self.root/'all-games.html').read_bytes(),self.old['all-games.html'])

    def test_existing_local_directory_preserved_by_link_and_unlink(self):
        self.folder.mkdir()
        path=self.folder/'fixture'
        path.write_bytes(b'keep')
        self.run_guide('link-guides')
        self.run_guide('unlink-guides')
        self.assertEqual(path.read_bytes(),b'keep')
        self.old_pages()

    def test_only_one_missing_page_prevents_any_template_writes(self):
        original=deploy.check_public
        def one_failure(key,expected=None):
            if key=='beamng-drive-mobile/index.html':
                return 'test HTTP 404'
            return original(key,expected)
        with patch.object(deploy,'check_public',side_effect=one_failure):
            with self.assertRaisesRegex(ValueError,'404'):
                self.run_guide('link-guides')
        self.old_pages()
        self.assertFalse(self.folder.exists())

    def test_install_verify_repeat_rollback(self):
        self.run_guide()
        self.assertEqual(len(FakeConnection.calls),16)
        self.assertEqual(set(FakeConnection.calls),set(PAGES)|{build.GUIDES+'guide.css',build.GUIDES+'sitemap.xml'})
        self.run_guide()
        for name,data in self.old.items():
            self.assertEqual((self.root/name).read_bytes(),data.replace(self.v2,self.v3))
        for path,data in FILES.items():self.assertEqual((self.folder/path).read_bytes(),data)
        self.run_guide('guides-rollback')
        self.old_pages()
        self.assertFalse(self.folder.exists())

    def test_no_template_body_loaded(self):
        original=os.pread
        def guarded(fd,length,pos):
            self.assertEqual(length,1)
            self.assertGreater(pos,2000)
            char=original(fd,length,pos)
            self.assertNotEqual(char,b'\xff')
            return char
        with patch.object(os,'pread',side_effect=guarded):
            self.run_guide()
            self.run_guide('guides-rollback')
        self.old_pages()

    def test_unexpected_url_and_redirect_never_enable_link(self):
        for code in [404,302,503,200]:
            FakeConnection.status=code
            FakeConnection.override=b'unexpected response'
            with self.assertRaises(ValueError):self.run_guide()
            self.old_pages()
            self.assertFalse(self.folder.exists())

    def test_directory_collision_refused(self):
        self.folder.mkdir()
        extra=self.folder/'existing'
        extra.write_bytes(b'already used')
        with self.assertRaises(ValueError):self.run_guide()
        self.assertEqual(extra.read_bytes(),b'already used')
        self.old_pages()
        self.assertFalse(FakeConnection.calls)

    def test_edited_site_preserved_on_rollback(self):
        self.run_guide()
        file=self.folder/'index.html'
        file.write_bytes(b'changed')
        with self.assertRaises(ValueError):self.run_guide('guides-rollback')
        self.assertEqual(file.read_bytes(),b'changed')

    def test_bad_template_stops_before_publish(self):
        p=self.root/'all-games.html'
        p.write_bytes(p.read_bytes().replace(b'mx-catalog',b'xx-catalog'))
        with self.assertRaises(ValueError):self.run_guide()
        self.assertFalse(self.folder.exists())
        self.assertFalse(FakeConnection.calls)

    def test_error_writing_second_template(self):
        replace=os.replace
        def swap(source,target):
            if target.name=='all-games.html': raise OSError('synthetic error')
            return replace(source,target)
        with patch.object(os,'replace',side_effect=swap):
            with self.assertRaises(OSError):self.run_guide()
        self.old_pages()
        self.assertFalse(self.folder.exists())

if __name__=='__main__':
    unittest.main()
