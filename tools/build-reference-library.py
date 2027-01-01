#!/usr/bin/env python3
"""Generate a reviewable reference-library theme map and canonical theme stubs.
Run from site root before publication. Explicit reference_topics overrides derived themes.
No source posts, network services, or external assets are changed. Requires PyYAML.
"""
from pathlib import Path
import argparse, json, re, yaml
ROOT = Path(__file__).resolve().parents[1]
def load(p): return yaml.safe_load(p.read_text())
def front(p): return yaml.safe_load(p.read_text().split('---', 2)[1])
def matches(m, themes):
    title=' '.join((m.get('title') or '',m.get('seo_title') or '',str(m.get('application') or '')))
    tags=' '.join(map(str,m.get('tags') or []))+' '+str(m.get('domain') or '')
    desc=str(m.get('description') or '')+' '+str(m.get('summary') or '')
    ranked=[]
    for t in themes:
        pattern=t['pattern']
        score=(12 if m.get('category') in t['categories'] else 0)+5*bool(re.search(pattern,title,re.I))+3*bool(re.search(pattern,tags,re.I))+bool(re.search(pattern,desc,re.I))
        if score>=3: ranked.append((score,t['id']))
    ranked.sort(key=lambda pair:(-pair[0],pair[1]))
    return [theme for _,theme in ranked[:4]]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    themes=load(ROOT/'_data/reference_themes.yml')
    data=load(ROOT/'_data/reference_library.yml')
    ids={x['id'] for x in themes}
    if len(ids)!=len(themes): raise ValueError('Duplicate theme ID')
    output={}; counts={x:0 for x in ids}
    for p in sorted((ROOT/'_posts').glob('*')):
        if p.suffix not in ('.md','.markdown','.html'):continue
        m=front(p)
        if m.get('category') not in data['categories']: continue
        key=m.get('permalink') or '/writing/'+p.stem[11:]+'/'
        explicit=m.get('reference_topics')
        found=matches(m,themes) if explicit is None else explicit
        if not isinstance(found,list) or not (set(found)<=ids) or len(found)!=len(set(found)):
            raise ValueError(f'Invalid reference_topics for {p}')
        if not found: raise ValueError(f'No theme for {p}; add explicit reference_topics')
        if key in output:raise ValueError(f'Duplicate permalink: {key}')
        output[key]=found
        for tag in found: counts[tag]+=1
    map_path=ROOT/'_data/reference_topic_map.json'
    expected=json.dumps(output,indent=2,sort_keys=True,ensure_ascii=False)+'\n'
    stale=[]
    if args.check:
        if not map_path.exists() or map_path.read_text()!=expected: stale.append(str(map_path))
    else: map_path.write_text(expected)
    for theme in themes:
        tag=theme['id']
        if counts[tag]<2: raise ValueError(f'Too few article records for meaningful hub: {tag}')
        path=ROOT/'library'/'themes'/tag/'index.html'
        text='---\nlayout: reference-theme\n'+yaml.safe_dump({'title':theme['title'],'seo_title':theme['title']+' | HPC Reference Library','description':theme['description'],'nav_section':'guides','reference_theme':tag,'permalink':f'/library/themes/{tag}/'},allow_unicode=True,sort_keys=False)+'---\n'
        if args.check:
            if not path.exists() or path.read_text()!=text: stale.append(str(path))
        else:
            path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
        print(f'{tag}: {counts[tag]} articles')
    print(f'{len(output)} article paths mapped to {len(themes)} themes')
    if stale: raise SystemExit('Stale generated files: '+', '.join(stale))
if __name__=='__main__': main()
