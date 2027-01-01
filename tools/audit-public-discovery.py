#!/usr/bin/env python3
"""Audit a production-equivalent static build; no network, tracking, or indexing claims."""
import argparse
import datetime as dt
import json
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import xml.etree.ElementTree as ET

ORIGIN = "https://www.wirewalk.com"
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "a": "http://www.w3.org/2005/Atom"}

class Head(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.title = ""; self.in_title = False; self.canonicals = []; self.descriptions = []
        self.robots = []; self.feeds = []; self.family = None
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title": self.in_title = True
        if tag == "link" and a.get("rel") == "canonical": self.canonicals.append(a.get("href", ""))
        if tag == "link" and a.get("type") == "application/atom+xml": self.feeds.append(a.get("href", ""))
        if tag == "meta":
            if a.get("name") == "description": self.descriptions.append(a.get("content", ""))
            if a.get("name") == "robots": self.robots.append(a.get("content", ""))
            if a.get("name") == "wirewalk-application-family": self.family = a.get("content")
    def handle_endtag(self, tag):
        if tag == "title": self.in_title = False
    def handle_data(self, data):
        if self.in_title: self.title += data

def local_path(root, url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != "www.wirewalk.com" or parsed.query or parsed.fragment:
        return None
    path = unquote(parsed.path)
    target = (root / path.lstrip("/")).resolve()
    if not target.is_relative_to(root): return None
    return target / "index.html" if path.endswith("/") else target

def audit(root):
    root = root.resolve()
    locs = [entry.text for entry in ET.parse(root/"sitemap.xml").findall(".//s:loc", NS)]
    failures = []; titles = defaultdict(list); descs = defaultdict(list); families = defaultdict(int)
    feeds = set(); pages = 0
    if len(locs) != len(set(locs)): failures.append("Duplicate sitemap URL")
    for url in locs:
        p = local_path(root, url)
        if not p or not p.is_file(): failures.append("Missing or noncanonical sitemap target: "+str(url)); continue
        if p.suffix != ".html": continue
        pages += 1
        page = Head(p.read_text(encoding="utf-8"))
        if page.canonicals != [url]: failures.append("Canonical mismatch: "+url)
        if not page.title.strip(): failures.append("Missing title: "+url)
        else: titles[page.title.strip()].append(url)
        if len(page.descriptions) != 1 or not page.descriptions[0].strip(): failures.append("Missing/duplicate description: "+url)
        else: descs[page.descriptions[0].strip()].append(url)
        if any("noindex" in r.lower() or "none" in r.lower().split(",") for r in page.robots):
            failures.append("Noindex URL in sitemap: "+url)
        if page.family: families[page.family] += 1
        feeds.update(page.feeds)
    for feed in sorted(feeds):
        p = local_path(root, feed)
        if not p or not p.is_file(): failures.append("Missing advertised feed: "+feed); continue
        try: doc = ET.parse(p).getroot()
        except ET.ParseError: failures.append("Invalid Atom XML: "+feed); continue
        if doc.tag != "{"+NS["a"]+"}feed": failures.append("Not an Atom feed: "+feed)
        entry_ids = [e.text for e in doc.findall("a:entry/a:id", NS)]
        if len(entry_ids) != len(set(entry_ids)): failures.append("Duplicate Atom entry: "+feed)
    return {"sitemap_urls": len(locs), "html_pages_checked": pages, "advertised_feeds_checked": len(feeds),
            "application_article_metadata": dict(families),
            "duplicate_titles": [v for v in titles.values() if len(v)>1],
            "duplicate_descriptions": [v for v in descs.values() if len(v)>1],
            "failures": failures,
            "limitations": "Static metadata/links only. Duplicate descriptions are review candidates, not proof of indexing trouble. No claim about Google indexing, ranking or traffic."}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__); p.add_argument("build", type=Path); p.add_argument("--output", type=Path)
    a = p.parse_args(); result = audit(a.build)
    out = json.dumps(result, indent=2)
    if a.output: a.output.write_text(out+"\n")
    else: print(out)
    raise SystemExit(bool(result["failures"]))
