#!/usr/bin/env python3
"""Validate rendered library theme links, reciprocal article links, counts and canonicals."""
import argparse,json
from pathlib import Path
from html.parser import HTMLParser
import yaml
class Page(HTMLParser):
    def __init__(self,p):
        super().__init__();self.links=set();self.canonical=None;self.records=[];self.h1=0;self.feed(p.read_text())
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='a' and 'href' in a:self.links.add(a['href'])
        if tag=='link' and a.get('rel')=='canonical':self.canonical=a.get('href')
        if tag=='h1': self.h1+=1
        if 'data-reference' in a:self.records.append(a)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);args=ap.parse_args()
    root=Path(__file__).resolve().parents[1];build=args.build
    mapping=json.loads((root/'_data/reference_topic_map.json').read_text())
    themes=yaml.safe_load((root/'_data/reference_themes.yml').read_text())
    resources=yaml.safe_load((root/'_data/reference_library.yml').read_text())['resources']
    def page(url):
        p=build/url.lstrip('/')
        if url.endswith('/'):p=p/'index.html'
        assert p.is_file(),url
        return Page(p)
    library=page('/library/')
    assert library.canonical=='https://www.wirewalk.com/library/' and library.h1==1
    assert len(library.records)==len(mapping)+len(resources),(len(library.records),len(mapping),len(resources))
    expected=set(mapping)|{r['url'] for r in resources}
    assert expected<=library.links,expected-library.links
    checked=0;cache={}
    for theme in themes:
        id=theme['id'];path=f'/library/themes/{id}/';assert path in library.links,path
        hub=page(path)
        assert hub.h1==1 and hub.canonical=='https://www.wirewalk.com'+path,path
        assert '/library/' in hub.links
        articles={u for u,ids in mapping.items() if id in ids}
        refs={r['url'] for r in resources if id in r['themes']}
        assert (articles|refs)<=hub.links,(path, (articles|refs)-hub.links)
        for url in articles:
            if url not in cache:cache[url]=page(url).links
            assert path in cache[url],(url,path)
            checked+=1
        for resource in resources:
            if id not in resource['themes']:continue
            if resource['url'] != '/applications/':
                assert path in page(resource['url']).links,(resource['url'],path)
            if resource.get('download'):
                assert resource['download'] in hub.links
                assert (build/resource['download'].lstrip('/')).is_file()
        print(id,len(articles),len(refs))
    for route in ['/', '/writing/', '/applications/', '/guides/']:
        assert '/library/' in page(route).links,route
    print(f'PASS: {len(library.records)} resource cards, {len(themes)} canonical themes, {checked} reciprocal article-theme links; 4 discovery paths.')
if __name__=='__main__':main()
