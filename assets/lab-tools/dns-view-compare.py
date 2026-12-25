#!/usr/bin/env python3
"""Compare two saved A/AAAA responses in the Google DoH JSON format, offline.

Exit 0: both contain the same reachable address set and alias path.
Exit 1: usable answer views differ, or only one has a usable address.
Exit 2: malformed, truncated, mismatched or unsupported input.
Exit 3: neither response contains usable addresses (not proof of outage).
No network access; only ASCII hostnames (use A-labels for IDNs).
"""
import argparse
import ipaddress
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path


def name(value):
    if not isinstance(value, str):
        raise ValueError("DNS name is not text")
    value = value.lower().removesuffix(".")
    if not 1 <= len(value) <= 253 or not all(
        re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
        for label in value.split(".")
    ):
        raise ValueError("only ASCII hostnames and A-labels are supported")
    return value + "."


@dataclass(frozen=True)
class View:
    query: str
    qtype: int
    status: int
    ad: str
    chain: tuple
    addresses: tuple
    ttl: tuple

    @property
    def usable(self):
        return self.status == 0 and bool(self.addresses)


def parse(data):
    if not isinstance(data, dict):
        raise ValueError("response is not a JSON object")
    status = data.get("Status")
    if type(status) is not int or not 0 <= status <= 4095:
        raise ValueError("missing or invalid DNS Status")
    tc = data.get("TC")
    if type(tc) is not bool or tc:
        raise ValueError("missing TC flag or truncated response")
    ad = data.get("AD")
    if ad is not None and type(ad) is not bool:
        raise ValueError("AD must be a boolean")
    questions = data.get("Question")
    if not isinstance(questions, list) or len(questions) != 1 or not isinstance(questions[0], dict):
        raise ValueError("expected one question")
    q = questions[0]
    query, qtype = name(q.get("name")), q.get("type")
    if type(qtype) is not int or qtype not in (1, 28):
        raise ValueError("only A and AAAA questions are supported")
    answers = data.get("Answer", [])
    if not isinstance(answers, list):
        raise ValueError("Answer must be a list")
    aliases, records = {}, {}
    for rr in answers:
        if not isinstance(rr, dict) or type(rr.get("type")) is not int:
            raise ValueError("invalid answer record")
        if rr["type"] not in (5, qtype):
            continue
        owner, ttl = name(rr.get("name")), rr.get("TTL")
        if type(ttl) is not int or not 0 <= ttl <= 2147483647:
            raise ValueError("missing or invalid TTL")
        if rr["type"] == 5:
            target = name(rr.get("data"))
            if owner in aliases and aliases[owner][0] != target:
                raise ValueError("conflicting CNAME targets")
            aliases[owner] = (target, min(ttl, aliases.get(owner, (target, ttl))[1]))
        else:
            if not isinstance(rr.get("data"), str):
                raise ValueError("address is not text")
            addr = ipaddress.ip_address(rr["data"])
            if "%" in rr["data"] or addr.version != (4 if qtype == 1 else 6):
                raise ValueError("address does not match question type")
            key = str(addr)
            bucket = records.setdefault(owner, {})
            bucket[key] = min(ttl, bucket.get(key, ttl))
    chain, seen, ttl = [query], {query}, []
    while chain[-1] in aliases:
        current = chain[-1]
        if current in records:
            raise ValueError("CNAME and queried address coexist at owner")
        target, remaining = aliases[current]
        if target in seen:
            raise ValueError("CNAME cycle")
        chain.append(target)
        seen.add(target)
        ttl.append(remaining)
    terminal = records.get(chain[-1], {})
    addresses = tuple(sorted(terminal, key=ipaddress.ip_address)) if status == 0 else ()
    ttl.extend(terminal[a] for a in addresses)
    return View(query, qtype, status, {True: "true", False: "false", None: "unknown"}[ad],
                tuple(chain), addresses, tuple(ttl))


def compare(a, b):
    if (a.query, a.qtype) != (b.query, b.qtype):
        raise ValueError("questions differ; compare the same name and record type")
    for label, view in (("left", a), ("right", b)):
        addresses = ", ".join(view.addresses) or "(none)"
        ttl = f"{min(view.ttl)}..{max(view.ttl)} s" if view.ttl else "(none)"
        print(f"{label}: Status={view.status} AD={view.ad}")
        print("  chain: " + " -> ".join(view.chain))
        print("  addresses: " + addresses)
        print("  answer TTL range: " + ttl)
    if not a.usable and not b.usable:
        print("Neither view contains a usable address; examine each DNS status.")
        return 3
    if a.usable and b.usable and (a.chain, a.addresses) == (b.chain, b.addresses):
        print("Same alias path and address set observed; no service-health conclusion.")
        return 0
    print("Views differ; investigate cache, routing, split DNS and authoritative data.")
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    args = parser.parse_args()
    try:
        return compare(*(parse(json.loads(path.read_text(encoding="utf-8")))
                         for path in (args.left, args.right)))
    except (OSError, ValueError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
