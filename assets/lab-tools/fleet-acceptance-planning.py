#!/usr/bin/env python3
"""Offline HPC acceptance planning. No cluster, network, or hardware actions."""
import argparse
import csv
import math
import statistics
from fractions import Fraction
from pathlib import Path

def detection(population, defective, sample):
    if not (population >= 1 and 1 <= defective <= population and 0 <= sample <= population):
        raise ValueError("Require population >= 1, 1 <= defective <= population, 0 <= sample <= population")
    if sample > population - defective:
        return Fraction(1)
    return 1 - Fraction(math.comb(population-defective, sample), math.comb(population, sample))

def minimum_sample(population, defective, probability):
    if not 0 < probability <= 1:
        raise ValueError("Target probability must be > 0 and <= 1")
    detection(population, defective, 0)
    low, high = 0, population
    while low < high:
        mid = (low + high)//2
        if detection(population, defective, mid) >= probability:
            high = mid
        else:
            low = mid + 1
    return low

def capacity(domains, width):
    if width < 1 or not domains or any(n < 0 for n in domains.values()):
        raise ValueError("Require positive width and nonnegative domain sizes")
    result = []
    for failed in [None, *sorted(domains)]:
        surviving = [n for name,n in domains.items() if name != failed]
        result.append((failed or 'none', sum(surviving), sum(n//width for n in surviving), max(surviving,default=0)))
    return result

def compare(rows):
    blocks = set()
    ratios = []
    for row in rows:
        key = row['block']
        if not key or key in blocks:
            raise ValueError("Each block needs a unique ID")
        blocks.add(key)
        if row['status'] != 'accepted' or row['order'] not in ('AB','BA'):
            raise ValueError("An incomplete/failed block or unknown order must be resolved, not dropped")
        a,b = float(row['a_seconds']),float(row['b_seconds'])
        if not (math.isfinite(a) and math.isfinite(b) and a > 0 and b > 0):
            raise ValueError("Times must be finite and positive")
        ratios.append(a/b)
    if not ratios:
        raise ValueError("No blocks")
    return len(ratios), min(ratios), statistics.median(ratios), max(ratios)

def costs(fixed, variable, provisioned, eligible, accepted):
    if not all(math.isfinite(x) and x >= 0 for x in (fixed,variable,provisioned,eligible,accepted)):
        raise ValueError("Inputs must be finite, nonnegative")
    if not 0 < accepted <= eligible <= provisioned:
        raise ValueError("Require 0 < accepted <= eligible <= provisioned")
    total = fixed + variable
    return total, total/provisioned, total/eligible, total/accepted

def main():
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest='mode',required=True)
    s=subs.add_parser('sample');s.add_argument('--population',type=int,required=True);s.add_argument('--defective',type=int,required=True);s.add_argument('--target',type=Fraction,required=True)
    s=subs.add_parser('domains');s.add_argument('--width',type=int,required=True);s.add_argument('--domain',action='append',required=True,help='name=eligible_units; repeat for each disjoint domain')
    s=subs.add_parser('pairs');s.add_argument('csv',type=Path)
    s=subs.add_parser('cost');s.add_argument('--fixed',type=float,required=True);s.add_argument('--variable',type=float,required=True);s.add_argument('--provisioned',type=float,required=True);s.add_argument('--eligible',type=float,required=True);s.add_argument('--accepted',type=float,required=True)
    n=p.parse_args()
    try:
        if n.mode=='sample':
            count=minimum_sample(n.population,n.defective,n.target)
            print(f"population={n.population} assumed_defective={n.defective}")
            print(f"minimum_sample={count} detection_probability={float(detection(n.population,n.defective,count)):.6f}")
        elif n.mode=='domains':
            domains={}
            for term in n.domain:
                label,val=term.split('=',1)
                if not label or label=='none' or label in domains:
                    raise ValueError("Domain names must be unique, nonempty and not 'none'")
                domains[label]=int(val)
            print("lost_domain,eligible_units,complete_groups,max_single_domain_units")
            for row in capacity(domains,n.width):
                print(','.join(map(str,row)))
        elif n.mode=='pairs':
            with n.csv.open(newline='',encoding='utf-8') as f:
                count,lo,mid,hi=compare(list(csv.DictReader(f)))
            print(f"blocks={count} A/B speedup min={lo:.3f} median={mid:.3f} max={hi:.3f}")
        else:
            total,pv,el,ac=costs(n.fixed,n.variable,n.provisioned,n.eligible,n.accepted)
            print(f"total={total:.2f} cost_per_provisioned_unit_hour={pv:.4f}")
            print(f"cost_per_eligible_unit_hour={el:.4f} cost_per_accepted_unit_hour={ac:.4f}")
    except (ValueError,KeyError,ZeroDivisionError,OSError) as e:
        p.error(str(e))

if __name__=='__main__':
    main()
