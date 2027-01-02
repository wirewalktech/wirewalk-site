#!/usr/bin/env python3
"""Offline directed-link capacity audit for explicit traffic paths. No network access."""
import argparse, json, re, sys
from pathlib import Path

class Invalid(ValueError):
    pass

def die(message):
    raise Invalid(message)

def obj(x, keys, where):
    if type(x) is not dict or set(x) != set(keys.split()):
        die(f'{where}: expected fields {keys}')
    return x

def ident(x, where):
    if not isinstance(x, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',x):
        die(f'{where}: invalid ID')
    return x

def integer(x, lo, hi, where):
    if type(x) is not int or not lo <= x <= hi:
        die(f'{where}: expected integer {lo}..{hi}')
    return x

def array(x, lo, hi, where):
    if type(x) is not list or not lo <= len(x) <= hi:
        die(f'{where}: expected {lo}..{hi} entries')
    return x

def index(rows, keys, where, lo, hi):
    result={}
    for row in array(rows, lo, hi, where):
        obj(row, keys, where)
        k=ident(row['id'],where)
        if k in result: die(f'{where}: duplicate {k}')
        result[k]=row
    return result

def unique_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out: die(f'duplicate JSON key {k}')
        out[k]=v
    return out

def parse_constant(v):
    die(f'not finite: {v}')

def audit(doc):
    obj(doc,'revision links demands scenarios','document')
    revision=ident(doc['revision'],'revision')
    links=index(doc['links'],'id src dst budget_mbps','links',1,256)
    demands=index(doc['demands'],'id src dst required_mbps','demands',1,128)
    scenarios=index(doc['scenarios'],'id unavailable paths','scenarios',1,32)
    for group,name,rate in [(links,'link','budget_mbps'),(demands,'demand','required_mbps')]:
        for key,row in group.items():
            if ident(row['src'],key)==ident(row['dst'],key):die(f'{name} {key}: identical endpoints')
            integer(row[rate],1,10**9,key)
    if 'normal' not in scenarios or scenarios['normal']['unavailable']!=[]:
        die('normal scenario with empty unavailable required')
    output=[]
    for sid,s in scenarios.items():
        unavailable=array(s['unavailable'],0,len(links),sid)
        for u in unavailable:
            if ident(u,sid) not in links:die(f'{sid}: unknown unavailable link {u}')
        if len(set(unavailable))!=len(unavailable):die(f'{sid}: duplicate unavailable link')
        disabled=set(unavailable)
        allocations={k:0 for k in demands}; load={k:0 for k in links}
        seen=set(); reasons=[]
        for p in array(s['paths'],0,512,sid):
            obj(p,'demand mbps links',sid)
            d=ident(p['demand'],sid)
            if d not in demands:die(f'{sid}: unknown demand {d}')
            mbps=integer(p['mbps'],1,10**9,sid)
            path=array(p['links'],1,64,sid)
            for l in path:
                if ident(l,sid) not in links:die(f'{sid}: unknown link {l}')
            key=(d,tuple(path))
            if key in seen:die(f'{sid}: duplicate demand/path')
            seen.add(key)
            node=demands[d]['src']; visited={node}
            for l in path:
                link=links[l]
                if link['src']!=node or link['dst'] in visited:die(f'{sid}/{d}: discontinuous or cyclic path at {l}')
                node=link['dst']; visited.add(node)
                if l in disabled:reasons.append(f'{d}: route uses unavailable {l}')
                load[l]+=mbps
            if node!=demands[d]['dst']:die(f'{sid}/{d}: wrong destination')
            allocations[d]+=mbps
        demand_rows=[]
        for d,x in demands.items():
            required=x['required_mbps']; actual=allocations[d]
            if actual!=required:reasons.append(f'{d}: allocated {actual} != required {required}')
            demand_rows.append(dict(id=d,required_mbps=required,allocated_mbps=actual))
        link_rows=[]
        for l,x in links.items():
            cap=0 if l in disabled else x['budget_mbps']
            if load[l]>cap:reasons.append(f'{l}: offered {load[l]} > budget {cap}')
            link_rows.append(dict(id=l,allocated_mbps=load[l],budget_mbps=cap,headroom_mbps=cap-load[l]))
        output.append(dict(id=sid,status='hold' if reasons else 'fits-declared-paths',reasons=reasons,demands=demand_rows,links=link_rows))
    return dict(revision=revision,status='hold' if any(s['reasons'] for s in output) else 'eligible-for-review',scenarios=output)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path);args=p.parse_args()
    try:
        with args.input.open('rb') as f:data=f.read(262145)
        if len(data)>262144:die('input exceeds 262144 bytes')
        doc=json.loads(data.decode('utf-8'),object_pairs_hook=unique_pairs,parse_constant=parse_constant)
        result=audit(doc)
    except (OSError,UnicodeError,ValueError,RecursionError) as e:
        print(json.dumps({'status':'invalid','error':str(e)}),file=sys.stderr);return 2
    print(json.dumps(result,indent=2));return 1 if result['status']=='hold' else 0
if __name__=='__main__':sys.exit(main())
