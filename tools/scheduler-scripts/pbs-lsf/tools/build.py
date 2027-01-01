#!/usr/bin/env python3
"""
Build the published scripts, the test case files and the catalogs from the
spec files in specs/. One spec entry is the single source for a script's
code, its CONFIG block, its catalog metadata and its test cases, so the three
cannot drift apart.

  python3 tools/build.py            # writes pbs/, lsf/, tests/cases/*.json
"""
import glob
import json
import os
import pprint
import re
import sys
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = json.load(open(os.path.join(ROOT, "tests", "confirmed_pbs_api.json")))
PBS_COMMIT = API["commit"]
LSF_DOC = "IBM Spectrum LSF 10.1.0 documentation (ibm.com/docs, SSWRJV_10.1.0)"
VERIFIED_DATE = "2027-01-01"

PBS_CATS = [
    ("submission-validation", "Submission validation",
     "Queuejob and modifyjob hooks that reject malformed or oversized requests before they reach the scheduler."),
    ("defaults-autofill", "Defaults and auto-fill",
     "Hooks that fill in missing walltime, memory, placement and environment values so users do not have to."),
    ("queue-routing", "Queue routing",
     "Hooks that place jobs in the right queue from their resource request and control who can move jobs between queues."),
    ("accounting-projects", "Accounts and projects",
     "Hooks that require, validate and lock the account or project a job is charged to, and check allocation balances."),
    ("priority-fairness", "Priority and fairness guards",
     "Hooks that cap user priority, throttle submissions and stop one user from monopolizing a queue."),
    ("gpu-policy", "GPU policy",
     "Hooks that validate GPU requests, keep CPU-only work off GPU nodes and check GPU health on the execution host."),
    ("arrays-interactive", "Job arrays and interactive jobs",
     "Limits and defaults for job arrays and interactive sessions."),
    ("hygiene", "Naming, paths and mail hygiene",
     "Hooks that keep job names, output paths, shells, environment variables and mail settings sane."),
    ("reservations-maintenance", "Reservations and maintenance windows",
     "Reservation policy hooks and guards that keep jobs from running into planned maintenance."),
    ("licenses", "Licenses",
     "Hooks and scheduler helper scripts for software license requests and license availability."),
    ("node-setup-cleanup", "Node setup and cleanup",
     "Execution host hooks for per-job scratch space, process cleanup, cache drops and job output."),
    ("health-load", "Node health and custom resources",
     "Execution host hooks that check node health, take bad nodes offline and publish custom resource values."),
    ("audit-notify", "Accounting, audit and notifications",
     "Hooks that write audit records for submissions, changes and job ends, and notify admins about problems."),
    ("energy-power", "Energy and power",
     "Hooks that measure job energy, publish node power draw and manage CPU frequency governors."),
    ("containers", "Containers",
     "Hooks that validate container image requests and clean up after containerized jobs."),
    ("admin-utilities", "Admin utilities",
     "Standalone Python command-line helpers for PBS administrators, not hooks."),
]
LSF_CATS = [
    ("submission-validation", "Submission validation",
     "esub scripts that reject jobs with missing or oversized run limits, memory, slots or malformed options."),
    ("defaults-autofill", "Defaults and auto-fill",
     "esub scripts that fill in missing bsub options such as run limit, memory, output files and application profile."),
    ("queue-routing", "Queue routing",
     "esub scripts that choose or correct the queue from the job request."),
    ("accounting-projects", "Projects and accounting",
     "esub scripts that require and validate the project, user group or job group a job is charged to."),
    ("priority-fairness", "Priority and fairness guards",
     "esub and epsub scripts that cap user priority, throttle submissions and limit pending jobs."),
    ("gpu-policy", "GPU policy",
     "esub scripts and execution-side checks for GPU requests and GPU health."),
    ("arrays-interactive", "Job arrays and interactive jobs",
     "Limits for job arrays and interactive sessions."),
    ("hygiene", "Naming, paths and mail hygiene",
     "esub scripts that keep job names, output paths, working directories and mail settings sane."),
    ("reservations-maintenance", "Reservations and maintenance windows",
     "Advance reservation checks and guards that keep jobs out of planned maintenance."),
    ("licenses", "Licenses",
     "esub checks and elim scripts for software license requests and license counts."),
    ("node-setup-cleanup", "Pre-exec and post-exec",
     "Queue-level and host-level pre-execution and post-execution scripts for scratch space and cleanup."),
    ("load-indices", "External load indices (elim)",
     "elim scripts that report site-defined dynamic resources to LIM for scheduling and host selection."),
    ("health-checks", "Host health checks",
     "Pre-exec checks and elims that keep jobs off unhealthy hosts."),
    ("audit-notify", "Audit logging and notifications",
     "epsub, eexec and post-exec scripts that record submissions and job ends and notify users or admins."),
    ("energy-power", "Energy and power",
     "Scripts that measure job energy, report host power draw and set CPU frequency policy."),
    ("containers", "Containers",
     "esub checks and job starters for container images and container runtimes."),
    ("job-starters", "Job starters",
     "Queue-level job starter wrappers that set up the environment around the user command."),
    ("admin-utilities", "Admin utilities",
     "Standalone helpers for LSF administrators."),
]

BANNED = re.compile(r"\b(leverag\w*|seamless\w*|robust\w*|cutting-edge|"
                    r"powerful|effortless\w*|streamlin\w*|best-in-class)\b",
                    re.I)
# qmgr flag for each custom resource the hooks expect: n = consumable,
# h = host-level. Server-level resources take no flag.
CUSTOM_FLAGS = {"ngpus": "nh", "scratch": "nh", "gpu_health": "h",
                "gpu_temp": "h", "load_ok": "h", "node_power_w": "h",
                "local_scratch_free": "h", "lic_solver": "", "health": "h",
                "gpu_model": "h", "ib_ok": "h", "kernel_version": "h",
                "mem_free": "h", "job_energy_j": "", "lustre_ok": "h"}
MISSING = set()
KEYS = ["slug", "title", "description", "kind", "language", "category",
        "summary", "how", "config", "install", "caveats", "file", "tested",
        "keywords", "related"]

ESUB_PRELUDE_SH = r'''# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}
# Reject the job. An esub that aborts must not write to the modify files.
reject() {
    echo "$*" >&2
    exit "${LSB_SUB_ABORT_VALUE:-97}"
}
# Change one bsub option for this job.
modify() {
    if printf '%s' "$2" | grep -Eq '^(Y|N|SUB_RESET|[0-9]+)$'; then
        echo "$1=$2" >> "$LSB_SUB_MODIFY_FILE"
    else
        echo "$1=\"$2\"" >> "$LSB_SUB_MODIFY_FILE"
    fi
}
# bmod and brestart also run esubs; their parameter file holds only the
# options being changed, so "option is missing" checks must skip them.
is_bmod() {
    [ "$(parm LSB_SUB_MODIFY)" = "Y" ] || [ "$(parm LSB_SUB_RESTART)" = "Y" ]
}
# Look up KEY in a "key:value key:value" table, else print the default.
lookup() {
    for kv in $1; do
        if [ "${kv%%:*}" = "$2" ]; then echo "${kv#*:}"; return; fi
    done
    echo "$3"
}
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}
'''

ESUB_PRELUDE_PY = r'''def read_parms():
    """Parse $LSB_SUB_PARM_FILE (option_name=value lines) into a dict."""
    parms = {}
    path = os.environ.get("LSB_SUB_PARM_FILE", "")
    if path and os.path.isfile(path):
        with open(path) as fh:
            for line in fh:
                if "=" not in line:
                    continue
                key, val = line.rstrip("\n").split("=", 1)
                if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
                    val = val[1:-1]
                parms[key] = val
    return parms


def reject(msg):
    """Reject the job. An aborting esub must not write to the modify files."""
    sys.stderr.write(msg + "\n")
    sys.exit(int(os.environ.get("LSB_SUB_ABORT_VALUE", "97")))


def modify(name, value):
    """Change one bsub option for this job."""
    value = str(value)
    bare = value in ("Y", "N", "SUB_RESET") or value.isdigit()
    with open(os.environ["LSB_SUB_MODIFY_FILE"], "a") as fh:
        fh.write(('%s=%s\n' if bare else '%s="%s"\n') % (name, value))


def is_bmod(parms):
    """bmod and brestart pass only the options being changed."""
    return parms.get("LSB_SUB_MODIFY") == "Y" or parms.get("LSB_SUB_RESTART") == "Y"
'''

PBS_FOOTER_OPEN = '''

e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
'''
PBS_FOOTER_CLOSED = '''

e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # This check is a policy gate, so an internal error rejects (fail closed).
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.reject("%s: internal hook error, contact the administrators" % e.hook_name)
'''


def pick_prelude(lang, body):
    """Return only the prelude helpers the script body actually uses."""
    if lang == "bash":
        # group comment lines with the function that follows them
        funcs, cur = [], ""
        for line in ESUB_PRELUDE_SH.strip("\n").split("\n"):
            cur += line + "\n"
            if line == "}":
                funcs.append(cur)
                cur = ""
        name = lambda f: re.search(r"^(\w+)\(\)", f, re.M).group(1)
        call = lambda n, text: re.search(r"(^|[\s;(|&!`])%s(\s|$|;|\))" % n, text, re.M)
    else:
        funcs = [f.strip("\n") + "\n" for f in
                 re.split(r"\n\n\n", ESUB_PRELUDE_PY.strip("\n"))]
        name = lambda f: re.search(r"^def (\w+)", f, re.M).group(1)
        call = lambda n, text: re.search(r"\b%s\(" % n, text)
    want, changed = set(), True
    while changed:
        changed = False
        for f in funcs:
            n = name(f)
            if n not in want:
                if call(n, body) or any(
                        call(n, g.replace("%s()" % n, "").replace("def %s(" % n, ""))
                        for g in funcs if name(g) in want and g is not f):
                    want.add(n)
                    changed = True
    sep = "" if lang == "bash" else "\n\n"
    picked = [f for f in funcs if name(f) in want]
    return ("" if lang == "bash" else "\n") + sep.join(picked) + \
        ("" if lang == "bash" else "\n")


def die(msg):
    sys.stderr.write("BUILD ERROR: %s\n" % msg)
    sys.exit(1)


def load_specs(coll):
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "specs", coll, "*.py"))):
        ns = {}
        hp = os.path.join(ROOT, "specs", "_helpers.py")
        exec(compile(open(hp).read(), hp, "exec"), ns)
        exec(compile(open(path).read(), path, "exec"), ns)
        for s in ns["SCRIPTS"]:
            s["_src"] = os.path.basename(path)
            out.append(s)
    return out


def wrap_comment(text, prefix="# ", width=78):
    return "\n".join(textwrap.wrap(text, width=width, initial_indent=prefix,
                                   subsequent_indent=prefix))


def py_literal(v):
    s = repr(v)
    if len(s) > 66 and isinstance(v, (dict, list, tuple)):
        s = pprint.pformat(v, width=74, sort_dicts=False)
    return s


def sh_literal(v):
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    return '"%s"' % str(v).replace('"', '\\"')


def render_config(spec, lang):
    lines = ["# " + "-" * 64 + " CONFIG"]
    if not spec["config"]:
        lines.append("# (nothing to configure)")
    for name, default, meaning in spec["config"]:
        lines.append(wrap_comment(meaning))
        if lang == "python":
            lines.append("%s = %s" % (name, py_literal(default)))
        else:
            lines.append("%s=%s" % (name, sh_literal(default)))
    lines.append("# " + "-" * 60 + " END CONFIG")
    return "\n".join(lines)


def hook_name(slug):
    return slug.replace("-", "_")


def pbs_install(spec):
    hn = hook_name(spec["slug"])
    if spec["kind"] == "admin utility":
        return spec["install"]
    ev = spec["event"]
    lines = []
    for r in spec.get("custom", []):
        t = API["test_only_custom_resources"][r]
        flag = CUSTOM_FLAGS[r]
        lines.append('# once, if the custom resource does not exist yet:')
        lines.append('qmgr -c "create resource %s type=%s%s"'
                     % (r, {"str": "string", "bool": "boolean"}.get(t, t),
                        (",flag=" + flag) if flag else ""))
    lines.append('qmgr -c "create hook %s"' % hn)
    lines.append('qmgr -c "set hook %s event = %s"'
                 % (hn, ('\\"%s\\"' % ev) if "," in ev else ev))
    if spec.get("order") is not None:
        lines.append('qmgr -c "set hook %s order = %d"' % (hn, spec["order"]))
    if spec.get("freq") is not None:
        lines.append('qmgr -c "set hook %s freq = %d"' % (hn, spec["freq"]))
    if spec.get("alarm") is not None:
        lines.append('qmgr -c "set hook %s alarm = %d"' % (hn, spec["alarm"]))
    lines.append('qmgr -c "import hook %s application/x-python default %s.py"'
                 % (hn, spec["slug"]))
    lines.append('qmgr -c "set hook %s enabled = true"' % hn)
    lines += spec.get("install_extra", [])
    return "\n".join(lines)


def lsf_install(spec):
    if spec.get("install"):
        return spec["install"]
    kind, app = spec["kind"], spec.get("app", "")
    f = os.path.basename(spec["file"])
    if kind in ("esub", "epsub"):
        return "\n".join([
            "cp %s $LSF_SERVERDIR/%s.%s" % (f, kind, app),
            "chmod 755 $LSF_SERVERDIR/%s.%s" % (kind, app),
            "# per job:        bsub -a %s ..." % app,
            "# for every job:  add to lsf.conf (space-separated list)",
            'LSB_ESUB_METHOD="%s"' % app,
        ] + spec.get("install_extra", []))
    if kind == "eexec":
        return "\n".join([
            "# LSF runs a single eexec for every job; merge with any existing one",
            "cp %s $LSF_SERVERDIR/eexec" % f,
            "chmod 755 $LSF_SERVERDIR/eexec",
        ] + spec.get("install_extra", []))
    if kind == "elim":
        res = spec["resources"]
        lines = ["cp %s $LSF_SERVERDIR/elim.%s" % (f, app),
                 "chmod 755 $LSF_SERVERDIR/elim.%s" % app,
                 "# lsf.shared, inside Begin Resource ... End Resource:",
                 "# RESOURCENAME  TYPE     INTERVAL  INCREASING  DESCRIPTION"]
        for r in res:
            lines.append("  %-13s %-8s %-9s %-11s (%s)" % (
                r[0], r[1], r[2], r[3], r[4]))
        lines += ["# lsf.cluster.<cluster_name>, inside Begin ResourceMap ... End ResourceMap:",
                  "# RESOURCENAME  LOCATION"]
        for r in res:
            lines.append("  %-13s %s" % (r[0], r[5] if len(r) > 5 else "[default]"))
        lines += ["lsadmin reconfig", "badmin mbdrestart"]
        return "\n".join(lines + spec.get("install_extra", []))
    param = {"pre-exec": "PRE_EXEC", "post-exec": "POST_EXEC",
             "host pre-exec": "HOST_PRE_EXEC",
             "host post-exec": "HOST_POST_EXEC",
             "job starter": "JOB_STARTER"}.get(kind)
    if param:
        dest = "/shared/lsf/scripts/%s" % f
        lines = ["cp %s %s && chmod 755 %s" % (f, dest, dest),
                 "# lsb.queues, inside the queue's Begin Queue ... End Queue:",
                 "%s = %s" % (param, dest), "badmin reconfig"]
        return "\n".join(lines + spec.get("install_extra", []))
    die("no install text for %s" % spec["slug"])


def render_pbs(spec):
    util = spec["kind"] == "admin utility"
    head = ["#!/usr/bin/env python3" if util else None,
            "# %s.py - %s" % (spec["slug"], spec["title"]), "#",
            wrap_comment(spec["summary"]), "#"]
    if util:
        head.append("# Kind: admin utility (run from the command line, not a hook).")
    else:
        head.append("# Hook event: %s" % spec["event"])
        if spec.get("custom"):
            head.append("# Needs site-defined custom resource(s): %s"
                        % ", ".join(spec["custom"]))
    if util:
        head.append("# Not tested against a live PBS server; tested with fixture input only.")
    else:
        head.append("# API names checked against OpenPBS commit %s." % PBS_COMMIT[:12])
        head.append("# Not tested on a live PBS server. Test on a non-production queue first.")
    out = "\n".join(h for h in head if h is not None) + "\n\n"
    imports = [i for i in spec.get("imports", "").split(";") if i.strip()]
    if not util:
        imports.append("import pbs")
    out += "\n".join(sorted(set(i.strip() for i in imports),
                            key=lambda s: (s == "import pbs", s))) + "\n\n"
    out += render_config(spec, "python") + "\n\n\n"
    out += re.sub(r"\n+(?=(?:def|class) )", "\n\n\n",
                  spec["body"].strip("\n")) + "\n"
    if not util:
        out += (PBS_FOOTER_CLOSED if spec.get("fail") == "closed"
                else PBS_FOOTER_OPEN)
    return out


def render_lsf(spec):
    lang = spec["language"]
    kind = spec["kind"]
    head = ["#!/bin/bash" if lang == "bash" else "#!/usr/bin/env python3",
            "# %s - %s" % (os.path.basename(spec["file"]), spec["title"]),
            "#", wrap_comment(spec["summary"]), "#",
            "# Kind: LSF %s" % kind,
            "# Interface names checked against the IBM Spectrum LSF 10.1 documentation.",
            "# Not tested on a live LSF cluster. Test with a non-production queue first."]
    out = "\n".join(head) + "\n\n"
    if lang == "python":
        imports = [i.strip() for i in spec.get("imports", "").split(";")
                   if i.strip()]
        if kind == "esub":
            imports += ["import os", "import sys"]
        out += "\n".join(sorted(set(imports))) + "\n\n"
    out += render_config(spec, lang) + "\n\n"
    body = spec["body"].strip("\n")
    if kind in ("esub", "epsub") and spec.get("prelude", True):
        out += pick_prelude(lang, body) + "\n"
    if lang == "python":
        body = re.sub(r"\n+(?=(?:def|class) )", "\n\n\n", body)
    out += body + "\n"
    return out


def validate(coll, specs, cats):
    errs = []
    slugs = [s["slug"] for s in specs]
    dup = set(x for x in slugs if slugs.count(x) > 1)
    if dup:
        die("%s duplicate slugs: %s" % (coll, dup))
    catslugs = set(c[0] for c in cats)
    for s in specs:
        w = "%s/%s (%s)" % (coll, s["slug"], s["_src"])
        if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", s["slug"]):
            errs.append(w + ": bad slug")
        if len(s["title"]) > 60:
            errs.append(w + ": title %d chars" % len(s["title"]))
        n = len(s["description"])
        if not 120 <= n <= 155:
            errs.append(w + ": description %d chars: %s" % (n, s["description"]))
        sched = "PBS" if coll == "pbs" else "LSF"
        if sched not in s["description"]:
            errs.append(w + ": description lacks scheduler name")
        if s["category"] not in catslugs:
            errs.append(w + ": unknown category " + s["category"])
        if not 2 <= len(s["how"]) <= 5:
            errs.append(w + ": how must have 2-5 items")
        nsent = len(re.findall(r"[.!?](\s|$)", s["summary"]))
        if not 2 <= nsent <= 3:
            errs.append(w + ": summary has %d sentences" % nsent)
        if len(s.get("caveats", [])) > 3:
            errs.append(w + ": too many caveats")
        if not 3 <= len(s["keywords"]) <= 6:
            errs.append(w + ": keywords must be 3-6")
        if not 2 <= len(s["related"]) <= 4:
            errs.append(w + ": related must be 2-4")
        for r in s["related"]:
            if r not in slugs or r == s["slug"]:
                if os.environ.get("BUILD_LAX"):
                    MISSING.add(r)
                else:
                    errs.append(w + ": bad related " + r)
        if len(s["tests"]) < 2:
            errs.append(w + ": needs at least 2 test cases")
        prose = " ".join([s["title"], s["description"], s["summary"]] +
                         s["how"] + s.get("caveats", []) +
                         [c[2] for c in s["config"]])
        if "\u2014" in prose or "\u2013" in prose:
            errs.append(w + ": dash in prose")
        m = BANNED.search(prose)
        if m:
            errs.append(w + ": banned word " + m.group(0))
        if "\u2014" in s["body"]:
            errs.append(w + ": em dash in body")
    if errs:
        die("\n  ".join(errs))


def build(coll, cats):
    specs = load_specs(coll)
    for s in specs:
        s.setdefault("caveats", [])
        s.setdefault("config", [])
        if coll == "pbs":
            s["language"] = "python"
            s.setdefault("kind", "%s hook" % s["event"].replace(",", " and ")
                         if "event" in s else None)
            s["file"] = "pbs/scripts/%s.py" % s["slug"]
        else:
            s["file"] = "lsf/scripts/%s.%s" % (
                s["slug"], "sh" if s["language"] == "bash" else "py")
    validate(coll, specs, cats)
    outdir = os.path.join(ROOT, coll, "scripts")
    os.makedirs(outdir, exist_ok=True)
    for old in glob.glob(os.path.join(outdir, "*")):
        os.remove(old)
    cases = {}
    entries = []
    for s in specs:
        text = render_pbs(s) if coll == "pbs" else render_lsf(s)
        path = os.path.join(ROOT, s["file"])
        with open(path, "w") as fh:
            fh.write(text)
        os.chmod(path, 0o755)
        ncase = len(s["tests"])
        if coll == "pbs" and s["kind"] != "admin utility":
            tested = ("Not run on a live PBS server. python3 -m py_compile, "
                      "static check that every pbs.* name, job, vnode, queue "
                      "and reservation attribute and built-in resource used "
                      "exists in OpenPBS commit %s, and %d cases against a "
                      "mock pbs module that enforces the per-event rules."
                      % (PBS_COMMIT[:12], ncase))
            mode = "hook"
        elif coll == "pbs":
            tested = ("Not run against a live PBS server. python3 -m "
                      "py_compile and %d command-line cases with PBS commands "
                      "or input files replaced by fixtures." % ncase)
            mode = "proc"
        else:
            chk = ("bash -n and shellcheck" if s["language"] == "bash"
                   else "python3 -m py_compile")
            how = {"esub": "run against fabricated LSB_SUB_PARM_FILE files, "
                           "checking the exit code and the contents of "
                           "LSB_SUB_MODIFY_FILE",
                   "elim": "run with external commands stubbed on PATH, "
                           "checking the first load update line for the "
                           "'count name value' format"}.get(
                s["kind"], "run with a fabricated job environment and "
                           "external commands stubbed on PATH, checking exit "
                           "code and side effects")
            tested = ("Not run on a live LSF cluster. %s, then %d cases %s."
                      % (chk, ncase, how))
            mode = "elim" if s["kind"] == "elim" else "proc"
        cases[s["slug"]] = {"file": s["file"], "mode": mode,
                            "event": s.get("event"), "kind": s["kind"],
                            "language": s["language"],
                            "custom": s.get("custom", []),
                            "tests": s["tests"]}
        entry = {
            "slug": s["slug"], "title": s["title"],
            "description": s["description"], "kind": s["kind"],
            "language": s["language"], "category": s["category"],
            "summary": s["summary"], "how": s["how"],
            "config": [{"name": c[0], "default": c[1], "meaning": c[2]}
                       for c in s["config"]],
            "install": pbs_install(s) if coll == "pbs" else lsf_install(s),
            "caveats": s["caveats"], "file": s["file"], "tested": tested,
            "keywords": s["keywords"], "related": s["related"],
        }
        assert list(entry.keys()) == KEYS
        entries.append(entry)
    used = set(e["category"] for e in entries)
    meta = {
        "collection": coll,
        "verified_against": (
            "OpenPBS source, github.com/openpbs/openpbs commit %s "
            "(2026-04-10): hook Python module, libpython event and "
            "attribute rules, attribute and resource definition tables. "
            "API names only; no live server." % PBS_COMMIT
            if coll == "pbs" else
            "%s: esub/epsub/eexec parameter table, environment variable "
            "reference, lsb.queues and lsf.conf references, external load "
            "index (elim) pages; elim and esub pages cross-read on the LSF "
            "9.1.3 mirror at hpc.dtu.dk. Documentation only; no live "
            "cluster." % LSF_DOC),
        "verified_date": VERIFIED_DATE,
        "categories": [{"slug": c[0], "title": c[1], "description": c[2]}
                       for c in cats if c[0] in used],
    }
    with open(os.path.join(ROOT, coll, "catalog.json"), "w") as fh:
        json.dump({"meta": meta, "scripts": entries}, fh, indent=1)
    os.makedirs(os.path.join(ROOT, "tests", "cases"), exist_ok=True)
    with open(os.path.join(ROOT, "tests", "cases", coll + ".json"), "w") as fh:
        json.dump(cases, fh, indent=1)
    bycat = {}
    for e in entries:
        bycat[e["category"]] = bycat.get(e["category"], 0) + 1
    print("%s: %d scripts" % (coll, len(entries)), bycat)


if __name__ == "__main__":
    build("pbs", PBS_CATS)
    build("lsf", LSF_CATS)
    if MISSING:
        print("related slugs not defined yet:", " ".join(sorted(MISSING)))
