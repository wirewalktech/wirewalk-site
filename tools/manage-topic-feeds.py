#!/usr/bin/env python3
"""Find missing application feed stubs and verify rendered Atom subscriptions.

By default, report missing or conflicting exact application metadata without writes.
Use --write-missing to create new feed stubs only (never overwrite existing feeds).
Use --build PATH to verify all topic feed IDs, memberships, fragments and links
against the rendered all-articles Atom feed. PyYAML required, as for verify-articles.py.
"""
import argparse
from collections import defaultdict
from pathlib import Path
import re
from urllib.parse import urlsplit, unquote
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
import yaml

NS = {"a": "http://www.w3.org/2005/Atom"}
DEFAULT_ROOT = Path(__file__).resolve().parents[1]


def read_front(path):
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])


def slug(name):
    # Jekyll's default slugify produces these values for current ASCII application metadata.
    # Non-ASCII names and punctuation-only names need deliberate review.
    if not name.isascii():
        raise ValueError(f"Review non-ASCII application slug manually: {name}")
    result = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not result:
        raise ValueError(f"Empty application slug: {name}")
    return result


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = set()
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("href"):
            self.links.add(attrs["href"])


def stub_path(family, name):
    return Path("applications") / family / "feeds" / (slug(name) + ".xml")


def stub_content(family, name):
    metadata = {
        "layout": None,
        "sitemap": False,
        "feed_title": f"Wirewalk: {name}",
        "feed_subtitle": f"{name} testing, optimization and scientific validation guides.",
        "feed_hub": f"/applications/{family}/#app-{slug(name)}",
        "feed_scope": "application",
        "feed_family": family,
        "feed_application": name,
    }
    return "---\n" + yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True) + "---\n{% include topic-atom.xml %}\n"


def expected_paths(root):
    families = {item["id"] for item in yaml.safe_load((root / "_data/application_families.yml").read_text())}
    applications = defaultdict(set)
    posts = {}
    for path in sorted((root / "_posts").glob("*.md")):
        meta = read_front(path)
        post_path = meta.get("permalink", "/writing/" + path.stem[11:] + "/")
        if post_path in posts:
            raise ValueError("Duplicate article permalink: " + post_path)
        posts[post_path] = meta
        family, name = meta.get("app_family"), meta.get("application")
        if family:
            if family not in families or not isinstance(name, str) or not name.strip():
                raise ValueError(f"Unknown family or missing application metadata: {path.name}")
            applications[family].add(name)
    paths = {}
    for family, names in sorted(applications.items()):
        for name in sorted(names):
            path = stub_path(family, name)
            if path in paths:
                raise ValueError(f"Application slug collision: {paths[path]} vs {(family, name)} — {path}")
            paths[path] = (family, name)
    return posts, paths


def validate(root, build, posts):
    errors = []
    config = yaml.safe_load((root / "_config.yml").read_text())
    base = config["url"].rstrip("/") + config.get("baseurl", "")
    all_ids = {node.text for node in ET.parse(build / "feed.xml").findall("a:entry/a:id", NS)}
    topic_count = 0
    for path in sorted(list((root / "applications").rglob("*.xml"))
                       + list((root / "writing/feeds").glob("*.xml"))
                       + [root / "writing/infrastructure-feed.xml"]):
        meta = read_front(path)
        if not meta.get("feed_scope"):
            continue
        expected = set()
        relative = path.relative_to(root)
        self_id = base + "/" + relative.as_posix()
        for post_path, post in posts.items():
            uid = base + post_path
            if uid not in all_ids:
                continue  # Unpublished future drafts are absent from the rendered all-articles feed.
            scope = meta["feed_scope"]
            families = post.get("app_family")
            categories = post.get("categories", post.get("category", []))
            if isinstance(categories, str):
                categories = [categories]
            include = ((scope == "applications" and bool(families))
                       or (scope in ("application-family", "application") and families == meta.get("feed_family")
                           and (scope == "application-family" or post.get("application") == meta.get("feed_application")))
                       or (scope == "infrastructure" and not families and bool(set(categories) & set(meta["feed_categories"]))))
            if include:
                expected.add(uid)
        try:
            feed = ET.parse(build / relative)
            ids = [node.text for node in feed.findall("a:entry/a:id", NS)]
            if feed.findtext("a:id", namespaces=NS) != self_id:
                errors.append(f"{relative}: incorrect feed id")
            self_link = feed.find("a:link[@rel='self']", NS)
            if self_link is None or self_link.attrib.get("href") != self_id:
                errors.append(f"{relative}: incorrect self link")
            if set(ids) != expected or len(ids) != len(set(ids)):
                errors.append(f"{relative}: missing={sorted(expected-set(ids))} unexpected={sorted(set(ids)-expected)} duplicates={len(ids)-len(set(ids))}")
            alt = feed.find("a:link[@rel='alternate']", NS)
            if alt is None or alt.attrib.get("href") != base + meta["feed_hub"]:
                errors.append(f"{relative}: incorrect alternate hub")
            else:
                target = urlsplit(alt.attrib["href"])
                hub = Page(build / target.path.lstrip("/") / "index.html")
                if target.fragment and unquote(target.fragment) not in hub.ids:
                    errors.append(f"{relative}: missing alternate hub anchor")
                if meta["feed_scope"] in ("applications", "application", "application-family"):
                    if "/" + relative.as_posix() not in hub.links:
                        errors.append(f"{relative}: missing discoverable hub link")
            topic_count += 1
        except (OSError, ET.ParseError) as exc:
            errors.append(f"{relative}: {exc}")
    return topic_count, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--write-missing", action="store_true")
    parser.add_argument("--build", type=Path)
    args = parser.parse_args()
    root = args.source.resolve()
    try:
        posts, paths = expected_paths(root)
        errors = []
        for path, (family, name) in sorted(paths.items()):
            file = root / path
            if file.exists():
                meta = read_front(file)
                if (meta.get("feed_family"), meta.get("feed_application")) != (family, name):
                    errors.append(f"{path}: existing mapping conflicts; manual review required")
            elif args.write_missing:
                file.parent.mkdir(parents=True, exist_ok=True)
                with file.open("x", encoding="utf-8") as output:
                    output.write(stub_content(family, name))
                print(f"Added {path}")
            else:
                errors.append(f"Missing {path}")
        print(f"Named application feed mappings: {len(paths)}")
        if args.build:
            count, build_errors = validate(root, args.build.resolve(), posts)
            errors.extend(build_errors)
            print(f"Parsed rendered topic feeds: {count}")
        for error in errors:
            print(error)
        return bool(errors)
    except (OSError, ValueError, ET.ParseError, yaml.YAMLError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
