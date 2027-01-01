#!/usr/bin/env python3
"""Create or check SHA-256 inventories of explicitly selected HPC evidence files.

For a trusted, quiescent local directory; no network, job submission or attestation.
Python 3.9+, standard library only. Emit JSON to stdout.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import sys

SCHEMA = "wirewalk-evidence-integrity-v1"


def relative_name(name):
    if not isinstance(name, str) or not name or any(ord(c) < 32 for c in name):
        raise ValueError("invalid evidence path")
    if "\\" in name or ":" in name or any(p in ("", ".", "..") for p in name.split("/")) or PurePosixPath(name).is_absolute():
        raise ValueError("use canonical relative POSIX file names only")
    return name


def digest(root, name):
    name = relative_name(name)
    path = root
    # Never follow directory or file symlinks; not a sandbox against malicious
    # concurrent mutation. Run on a private, finished collection.
    for part in name.split("/"):
        path = path / part
        if path.is_symlink():
            raise ValueError(f"symlink rejected: {name}")
    before = path.stat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError(f"not a regular file: {name}")
    h = hashlib.sha256()
    n = 0
    with path.open("rb") as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            n += len(block)
            h.update(block)
    after = path.stat()
    if n != before.st_size or (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise ValueError(f"file changed while hashing: {name}")
    return {"path": name, "bytes": n, "sha256": h.hexdigest()}


def unique_names(names):
    clean = [relative_name(n) for n in names]
    if not clean or len(set(clean)) != len(clean):
        raise ValueError("provide one or more distinct evidence paths")
    return sorted(clean)


def seal(root, names):
    return {"schema": SCHEMA, "files": [digest(root, name) for name in unique_names(names)]}


def validate_manifest(data):
    if not isinstance(data, dict) or set(data) != {"schema", "files"} or data["schema"] != SCHEMA or not isinstance(data["files"], list):
        raise ValueError("unsupported inventory schema")
    names = []
    for record in data["files"]:
        if not isinstance(record, dict) or set(record) != {"path", "bytes", "sha256"}:
            raise ValueError("invalid file record")
        names.append(relative_name(record["path"]))
        if type(record["bytes"]) is not int or record["bytes"] < 0 or not isinstance(record["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", record["sha256"]):
            raise ValueError("invalid byte count or SHA-256")
    unique_names(names)


def check(root, data):
    validate_manifest(data)
    results = []
    for expected in sorted(data["files"], key=lambda r: r["path"]):
        name = expected["path"]
        try:
            observed = digest(root, name)
            outcome = "match" if observed == expected else "changed"
        except FileNotFoundError:
            outcome = "missing"
        except (OSError, ValueError):
            outcome = "unreadable_or_unsafe"
        results.append({"path": name, "status": outcome})
    return {"schema": SCHEMA, "all_match": all(r["status"] == "match" for r in results),
            "checked": len(results), "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("seal").add_argument("paths", nargs="+")
    sub.add_parser("check").add_argument("manifest", type=Path)
    opts = parser.parse_args()
    try:
        root = opts.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("root must be a directory")
        if opts.action == "seal":
            result = seal(root, opts.paths)
        else:
            with opts.manifest.open(encoding="utf-8") as stream:
                result = check(root, json.load(stream))
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return 0 if opts.action == "seal" or result["all_match"] else 1
    except (OSError, ValueError) as error:
        print(f"inventory error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
