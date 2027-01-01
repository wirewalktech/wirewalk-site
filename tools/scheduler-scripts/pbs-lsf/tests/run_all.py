#!/usr/bin/env python3
"""
Run every check for both collections. Exit status is non-zero on any failure.

  python3 tests/run_all.py            # everything
  python3 tests/run_all.py -v         # list each failing case in full
  python3 tests/run_all.py pbs slug   # one script

What is checked (none of this is a live scheduler):
  PBS  - py_compile; static scan that every pbs.<name>, every attribute name
         and every literal resource name is in tests/confirmed_pbs_api.json
         (generated from the OpenPBS sources); each hook run against the mock
         pbs module with at least two cases.
  LSF  - bash -n and shellcheck (bash) or py_compile (python); static scan
         that every LSB_*/LSF_*/LS_* name is in tests/confirmed_lsf_names.json
         (each with the IBM doc URL that confirms it); esubs run against
         fabricated parameter files; elims run once with stubbed commands.
  both - catalog.json schema and field-length rules.
"""
import ast
import builtins
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys

os.environ["TZ"] = "UTC"  # test timestamps are written for UTC
import time as _t  # noqa: E402
_t.tzset()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pbs_harness  # noqa: E402
import proc_harness  # noqa: E402

API = json.load(open(os.path.join(HERE, "confirmed_pbs_api.json")))
LSF_NAMES = json.load(open(os.path.join(HERE, "confirmed_lsf_names.json")))
KEYS = ["slug", "title", "description", "kind", "language", "category",
        "summary", "how", "config", "install", "caveats", "file", "tested",
        "keywords", "related"]

# ---------------------------------------------------------- PBS static scan
PBS_ATTRS = set()
for key in ("job_attrs", "node_attrs", "queue_attrs", "resv_attrs",
            "server_attrs", "event_fixed_attrs"):
    PBS_ATTRS |= set(API[key])
for plist in API["event_params"].values():
    PBS_ATTRS |= set(plist)
for names in API["object_methods"].values():
    PBS_ATTRS |= set(names)
PBS_MODULE = set(API["module_names"])
BUILTIN_RESC = set(API["builtin_resources"])
RESC_HOLDERS = ("Resource_List", "resources_used", "resources_available",
                "resources_assigned", "resources_default", "resources_max",
                "resources_min")


def python_known_attrs(tree):
    """Attribute names that are plain Python, not PBS: methods of built-in
    types, names exported by the stdlib modules the script imports, and a
    few result-object types those modules return."""
    import datetime
    import grp
    import io
    import pwd
    import time
    # instance attributes that dir(class) does not list
    known = {"returncode", "stdout", "stderr", "pid", "args", "errno",
             "strerror", "filename", "code"}
    for t in (str, bytes, dict, list, set, tuple, int, float, Exception,
              io.TextIOWrapper, io.StringIO, time.struct_time,
              pwd.struct_passwd, grp.struct_group, os.stat_result,
              re.Match, re.Pattern, subprocess.CompletedProcess,
              subprocess.Popen, datetime.datetime, datetime.timedelta,
              datetime.date, os.statvfs_result, type(os.environ),
              type(os.uname())):
        known |= set(dir(t))
    for node in ast.walk(tree):
        mods = []
        if isinstance(node, ast.Import):
            mods = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mods = [node.module]
        for m in mods:
            if m == "pbs":
                continue
            try:
                mod = __import__(m, fromlist=["x"])
                known |= set(dir(mod))
                known.add(m.split(".")[-1])
                if m == "os":
                    known |= set(dir(os.path))
                if m == "urllib.request":
                    import urllib.request
                    known |= {"request", "status", "read", "getcode"}
                if m == "json":
                    known |= {"JSONDecodeError"}
                if m == "socket":
                    import socket
                    known |= set(dir(socket.socket))
                if m == "smtplib":
                    import smtplib
                    known |= set(dir(smtplib.SMTP))
                if m == "email.message":
                    import email.message
                    known |= set(dir(email.message.EmailMessage))
                if m == "fcntl":
                    pass
            except Exception:
                pass
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            known.add(node.name)
    return known


def pbs_static(path, custom):
    problems = []
    src = open(path).read()
    tree = ast.parse(src)
    known = python_known_attrs(tree)
    allowed_resc = BUILTIN_RESC | set(custom)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            base = node.value
            if isinstance(base, ast.Name) and base.id == "pbs":
                if node.attr not in PBS_MODULE:
                    problems.append("pbs.%s is not a confirmed module name"
                                    % node.attr)
                continue
            if node.attr in PBS_ATTRS or node.attr in known:
                continue
            problems.append("attribute .%s is neither a confirmed PBS "
                            "attribute nor a known Python one" % node.attr)
        elif isinstance(node, ast.Subscript):
            seg = ast.get_source_segment(src, node.value) or ""
            key = node.slice
            if seg.endswith(RESC_HOLDERS) and isinstance(key, ast.Constant) \
                    and isinstance(key.value, str):
                if key.value not in allowed_resc:
                    problems.append("resource %r is not built in and not "
                                    "declared as custom" % key.value)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in ("_rl", "_ru", "_ra") \
                and len(node.args) >= 2:
            a = node.args[1]
            if isinstance(a, ast.Constant) and a.value not in allowed_resc:
                problems.append("resource %r is not built in and not "
                                "declared as custom" % a.value)
    for name in custom:
        if name not in API["test_only_custom_resources"]:
            problems.append("custom resource %s unknown to the mock" % name)
    if "import pbs" in src and "e.accept()" not in src and \
            "e.reject(" not in src:
        problems.append("hook never calls accept or reject")
    return problems


# ---------------------------------------------------------- LSF static scan
LSF_TOKEN = re.compile(r"\b(LSB_[A-Z0-9_]+|LSF_[A-Z0-9_]+|LS_[A-Z0-9_]+|"
                       r"ELIM_ABORT_VALUE)\b")


def lsf_static(path, language):
    problems = []
    src = open(path).read()
    confirmed = set(LSF_NAMES["names"])
    for tok in sorted(set(LSF_TOKEN.findall(src))):
        if tok not in confirmed:
            problems.append("%s is not in confirmed_lsf_names.json" % tok)
    if language == "bash":
        p = subprocess.run(["bash", "-n", path], capture_output=True,
                           text=True)
        if p.returncode:
            problems.append("bash -n: " + p.stderr.strip())
        if SHELLCHECK:
            p = subprocess.run([SHELLCHECK, "-s", "bash", "-S", "warning",
                                path], capture_output=True, text=True)
            if p.returncode:
                problems.append("shellcheck:\n" + p.stdout.strip())
    return problems


def compile_ok(path):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        try:
            py_compile.compile(path, doraise=True,
                               cfile=os.path.join(d, "x.pyc"))
            return []
        except py_compile.PyCompileError as exc:
            return ["py_compile: %s" % exc]


# ------------------------------------------------------------- catalog
def check_catalog(coll):
    problems = []
    cat = json.load(open(os.path.join(ROOT, coll, "catalog.json")))
    meta = cat["meta"]
    if meta["collection"] != coll:
        problems.append("meta.collection")
    cats = set(c["slug"] for c in meta["categories"])
    slugs = [s["slug"] for s in cat["scripts"]]
    sched = "PBS" if coll == "pbs" else "LSF"
    for s in cat["scripts"]:
        w = s.get("slug", "?") + ": "
        if list(s.keys()) != KEYS:
            problems.append(w + "keys differ from contract")
            continue
        if slugs.count(s["slug"]) != 1:
            problems.append(w + "duplicate slug")
        if len(s["title"]) > 60:
            problems.append(w + "title too long")
        if not 120 <= len(s["description"]) <= 155:
            problems.append(w + "description length %d"
                            % len(s["description"]))
        if sched not in s["description"]:
            problems.append(w + "description lacks scheduler name")
        if s["category"] not in cats:
            problems.append(w + "category")
        if s["language"] not in ("python", "bash"):
            problems.append(w + "language")
        if not 2 <= len(s["how"]) <= 5:
            problems.append(w + "how length")
        if len(s["caveats"]) > 3:
            problems.append(w + "caveats length")
        if not 3 <= len(s["keywords"]) <= 6:
            problems.append(w + "keywords length")
        if not 2 <= len(s["related"]) <= 4 or \
                (not os.environ.get("BUILD_LAX") and
                 any(r not in slugs or r == s["slug"] for r in s["related"])):
            problems.append(w + "related")
        path = os.path.join(ROOT, s["file"])
        if not os.path.isfile(path):
            problems.append(w + "file missing")
            continue
        src = open(path).read()
        for c in s["config"]:
            if list(c.keys()) != ["name", "default", "meaning"]:
                problems.append(w + "config keys")
            elif not re.search(r"^%s ?= ?" % re.escape(c["name"]), src, re.M):
                problems.append(w + "config knob %s not in script" % c["name"])
        if not s["install"].strip() or not s["tested"].startswith("Not run"):
            problems.append(w + "install/tested")
        text = json.dumps(s, ensure_ascii=False)
        if "\u2014" in text or "\u2013" in text:
            problems.append(w + "dash character in catalog text")
    return cat, problems


# ------------------------------------------------------------------ main
def run_collection(coll, only=None, verbose=False):
    cat, cat_problems = check_catalog(coll)
    cases = json.load(open(os.path.join(HERE, "cases", coll + ".json")))
    failures = [("catalog", p) for p in cat_problems]
    ncases = nscripts = 0
    for entry in cat["scripts"]:
        slug = entry["slug"]
        if only and slug != only:
            continue
        nscripts += 1
        info = cases.get(slug)
        path = os.path.join(ROOT, entry["file"])
        if info is None or len(info["tests"]) < 2:
            failures.append((slug, "fewer than two test cases"))
            continue
        probs = []
        if entry["language"] == "python":
            probs += compile_ok(path)
        if coll == "pbs" and info["mode"] == "hook":
            probs += pbs_static(path, info["custom"])
            outcomes = set()
            for case in info["tests"]:
                ncases += 1
                ps, sig = pbs_harness.run_case(path, info["event"], case)
                outcomes.add(sig)
                for p in ps:
                    probs.append("[%s] %s" % (case["name"], p))
            if len(outcomes) < 2:
                probs.append("test cases do not cover two different paths")
        else:
            if coll == "lsf":
                probs += lsf_static(path, entry["language"])
            for case in info["tests"]:
                ncases += 1
                for p in proc_harness.run_case(path, entry["language"],
                                               info["mode"], case):
                    probs.append("[%s] %s" % (case["name"], p))
        failures += [(slug, p) for p in probs]
    for slug, p in failures:
        print("FAIL %s/%s: %s" % (coll, slug, p if verbose else
                                  p.splitlines()[0][:300]))
    extra = ""
    if coll == "lsf":
        extra = ", shellcheck %s" % ("on" if SHELLCHECK else "NOT AVAILABLE")
    print("%s: %d scripts, %d cases, %d failures%s"
          % (coll.upper(), nscripts, ncases, len(failures), extra))
    return len(failures)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "-v"]
    verbose = "-v" in sys.argv
    SHELLCHECK = shutil.which("shellcheck")
    colls = [args[0]] if args else ["pbs", "lsf"]
    only = args[1] if len(args) > 1 else None
    total = 0
    for c in colls:
        total += run_collection(c, only, verbose)
    sys.exit(1 if total else 0)
