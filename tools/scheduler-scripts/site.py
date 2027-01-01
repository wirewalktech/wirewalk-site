#!/usr/bin/env python3
"""Render the scheduler script libraries into the Jekyll site.

Slurm entries come from gen.py specs (built and tested here). PBS and LSF
entries come from catalog.json files that follow the same page contract.
Usage: site.py <site-root> [--pbs DIR] [--lsf DIR]
"""
import json, os, re, shutil, sys, tarfile, io, textwrap
import gen

TODAY = "2027-01-01"

LIBS = {
    "slurm-lua": dict(coll="slurm_lua", title="Slurm Lua scripts", h1="Slurm Lua script library", lang="lua", ext="lua",
                      sched="Slurm", verified="Slurm %s source" % gen.SLURM_VER),
    "pbs-hooks": dict(coll="pbs_hooks", title="PBS hook scripts", h1="PBS hook script library", lang="python", ext="py",
                      sched="PBS", verified=""),
    "lsf-scripts": dict(coll="lsf_scripts", title="LSF esub and elim scripts", h1="LSF esub and elim script library", lang="bash",
                        ext="sh", sched="LSF", verified=""),
}

KIND = {
    "job_submit": dict(label="Slurm job_submit/lua script", short="job_submit.lua", where=(
        "This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun "
        "allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. "
        "It runs inside the controller, so it cannot be bypassed from the client side.")),
    "cli_filter": dict(label="Slurm cli_filter/lua script", short="cli_filter.lua", where=(
        "This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the "
        "submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the "
        "request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the "
        "user's terminal and the controller does no extra work.")),
    "jobcomp": dict(label="Slurm jobcomp/lua script", short="jobcomp.lua", where=(
        "This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job "
        "finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.")),
    "burst_buffer": dict(label="Slurm burst_buffer/lua script", short="burst_buffer.lua", where=(
        "This is a `burst_buffer/lua` script. slurmctld calls its `slurm_bb_*` functions at fixed points in a job's "
        "life: when the job is submitted, before it starts, and after it ends. The file defines every function the "
        "plugin requires; the ones this script does not need simply return success.")),
    "program": dict(label="Slurm %s in Lua", short="Lua program", where=""),
}

INSTALL = {
    "job_submit": """1. Copy the script to the directory that holds `slurm.conf` on the controller (and backup controller) and name it `job_submit.lua`.
2. Set `JobSubmitPlugins=lua` in `slurm.conf`.
3. Restart slurmctld the first time you enable the plugin. After that, slurmctld notices edits to the file on its own.
4. Submit a test job from a non-privileged account and watch `slurmctld.log`.

Slurm loads one `job_submit.lua`. To run this rule together with others, keep each in its own file and use the [rule chain loader](/slurm-lua/job-submit-chain/).""",
    "cli_filter": """1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.""",
    "jobcomp": """1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.""",
    "burst_buffer": """1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `burst_buffer.lua`.
2. Set `BurstBufferType=burst_buffer/lua` in `slurm.conf` and create `burst_buffer.conf` (the default directive prefix is `#BB_LUA`).
3. Restart slurmctld, then check with `scontrol show burstbuffer`.""",
}

PROGRAM_CONF = {
    "Prolog": ("Prolog=/etc/slurm/prolog.d/%s", "all compute nodes"),
    "Epilog": ("Epilog=/etc/slurm/epilog.d/%s", "all compute nodes"),
    "PrologSlurmctld": ("PrologSlurmctld=/etc/slurm/%s", "the controller"),
    "EpilogSlurmctld": ("EpilogSlurmctld=/etc/slurm/%s", "the controller"),
    "TaskProlog": ("TaskProlog=/etc/slurm/%s", "all compute nodes"),
    "TaskEpilog": ("TaskEpilog=/etc/slurm/%s", "all compute nodes"),
    "HealthCheckProgram": ("HealthCheckProgram=/etc/slurm/%s\nHealthCheckInterval=300\nHealthCheckNodeState=ANY", "all compute nodes"),
    "RebootProgram": ("RebootProgram=/etc/slurm/%s", "all compute nodes"),
    "ResumeProgram": ("ResumeProgram=/etc/slurm/%s", "the controller"),
    "SuspendProgram": ("SuspendProgram=/etc/slurm/%s", "the controller"),
    "UnkillableStepProgram": ("UnkillableStepProgram=/etc/slurm/%s", "all compute nodes"),
    "MailProg": ("MailProg=/etc/slurm/%s", "the controller"),
    "SrunProlog": ("SrunProlog=/etc/slurm/%s", "all submit hosts"),
    "SrunEpilog": ("SrunEpilog=/etc/slurm/%s", "all submit hosts"),
}


def first_sentence(text):
    return re.split(r"(?<=[.!?])\s", text.strip())[0]


def meta_desc(summary, suffix):
    s = " ".join(summary.split())
    if len(s) > 158:
        out = ""
        for sent in re.split(r"(?<=[.!?])\s", s):
            if len(out) + len(sent) + 1 <= 158:
                out = (out + " " + sent).strip()
            else:
                break
        if len(out) < 90:
            out = s[:155].rsplit(" ", 1)[0].rstrip(",;:") + "..."
        s = out
    if len(s) < 105 and len(s) + 1 + len(suffix) <= 160:
        s = s + " " + suffix
    return s


def yq(s):
    return json.dumps(s, ensure_ascii=False)


def short(v, n=64):
    s = str(v).replace("\n", "\\n")
    return s if len(s) <= n else s[: n - 1] + "…"


def code(s):
    s = str(s).replace("|", "&#124;")
    if "`" in s:
        return "<code>" + s.replace("&", "&amp;").replace("<", "&lt;").replace("&amp;#124;", "&#124;") + "</code>"
    return "`" + s + "`"


def lv(v):
    if isinstance(v, str) and v.startswith("@slurm."):
        return v[7:]
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return '"' + short(v, 48) + '"'
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return short(v, 48)


def describe_case(e, T):
    """Return (given, result) text for one test case."""
    k = e["kind"]
    given, result = [], []
    d = T.get("d", {})
    if k == "job_submit":
        for key, v in d.items():
            if key == "environment":
                given.append("environment " + ", ".join("%s=%s" % (a, short(b, 30)) for a, b in v.items()))
            else:
                given.append("%s = %s" % (key, lv(v)))
        if not d:
            given.append("a request with nothing set")
        if T.get("rec"):
            given.append("as `scontrol update` of a job with " + ", ".join("%s=%s" % (a, lv(b)) for a, b in T["rec"].items() if a != "job_id"))
        if T.get("uid") == 0:
            given.append("submitted by root")
        elif T.get("uid") not in (None, 1000):
            given.append("submitted by uid %s" % T["uid"])
    elif k == "cli_filter":
        cmd = d.get("type", "sbatch")
        opts = ["--%s=%s" % (a, b) for a, b in d.items() if a not in ("type", "argv")]
        if d.get("argv"):
            opts.append(" ".join(d["argv"]))
        given.append((cmd + " " + " ".join(opts)).strip())
        if T.get("phase") == "defaults":
            given.append("defaults pass")
        if T.get("phase") == "post":
            given.append("after job %s is submitted" % T.get("job_id", 1234))
    elif k == "jobcomp":
        st = gen_state(d.get("job_state", 3))
        bits = ["state %s" % st]
        for key in ("time_limit", "restart_cnt", "total_nodes", "tres_fmt_alloc_str", "exit_code", "admin_comment"):
            if key in d and d[key] != JOBREC_BASE.get(key):
                bits.append("%s = %s" % (key, lv(d[key])))
        if d.get("end_time") is not None and d.get("start_time") and d["end_time"] - d["start_time"] != 3600:
            bits.append("ran %d s" % (d["end_time"] - d["start_time"]))
        given.append('event "%s", job in %s' % (T.get("event", "job finish"), ", ".join(bits)))
    elif k == "burst_buffer":
        args = [lv(a) if not isinstance(a, dict) else "job_info" for a in T.get("args", [])]
        given.append("%s(%s)" % (T["fn"], ", ".join(args)))
    elif k == "program":
        if T.get("arg"):
            given.append("arguments: " + " ".join(short(a, 50) for a in T["arg"]))
        ev = {a: b for a, b in (T.get("env") or {}).items() if a not in BASE_ENV or BASE_ENV[a] != b}
        if ev:
            given.append(", ".join("%s=%s" % (a, short(b, 30)) for a, b in ev.items()))
        elif not T.get("arg") and not T.get("popen") and not T.get("files"):
            given.append("a normal job environment" if T.get("env") else "no job environment")
    for pat, out in (T.get("popen") or {}).items():
        given.append("`%s` prints %s" % (short(pat.strip(), 34), ('"' + short(out.strip(), 44) + '"') if out.strip() else "nothing"))
    for pat, rc in (T.get("exec") or {}).items():
        given.append("`%s` exits %d" % (short(pat.strip(), 34), rc))
    for path, content in (T.get("files") or {}).items():
        if len(content) > 400 and content.lstrip().startswith("--"):
            given.append("%s holds the %s rule" % (os.path.basename(path), os.path.basename(path).split("-", 1)[-1].replace(".lua", "")))
        else:
            given.append("%s contains %s" % (path, ('"' + short(content.strip(), 44) + '"') if content.strip() else "nothing"))
    if T.get("now"):
        import datetime
        given.append("at " + datetime.datetime.fromtimestamp(T["now"], datetime.timezone.utc).strftime("%a %Y-%m-%d %H:%M UTC"))
    if T.get("calls"):
        given.append("repeated %d times" % T["calls"] + (", %d s apart" % T["tick"] if T.get("tick") else ""))
    for name in (T.get("resvs") or {}):
        given.append("reservation %s exists" % name)
    if T.get("jobs"):
        n = len(T["jobs"])
        given.append("%d job%s already in the queue" % (n, "" if n == 1 else "s"))
    if T.get("qos_prio"):
        given.append("QOS priorities " + ", ".join("%s=%s" % kv for kv in T["qos_prio"].items()))
    if T.get("parts") is not None:
        given.append("partitions: " + ", ".join("%s (state_up=%s)" % (n, p.get("state_up", "?")) for n, p in T["parts"].items()))

    rc = T.get("rc")
    if k in ("job_submit", "cli_filter", "burst_buffer"):
        if rc in (None, "OK"):
            result.append("accepted" if k != "burst_buffer" else "returns slurm.SUCCESS")
        elif rc == "ERROR":
            result.append("rejected (slurm.ERROR)" if k != "burst_buffer" else "returns slurm.ERROR")
        else:
            result.append("rejected (slurm.%s)" % rc)
    if k == "program" and T.get("exit") is not None:
        result.append("exit %d" % T["exit"])
    for key, v in (T.get("out") or {}).items():
        if v == "@unset":
            result.append("%s left unset" % key)
        elif key == "environment":
            result.append("environment " + ", ".join("%s=%s" % kv for kv in v.items()))
        else:
            result.append("%s = %s" % (key, lv(v)))
    if T.get("msg"):
        result.append('message contains "%s"' % short(T["msg"], 70))
    if T.get("ret"):
        result.append('returns "%s"' % short(T["ret"], 60))
    for c in T.get("ran") or []:
        result.append("runs `%s`" % short(c, 78))
    for c in T.get("nran") or []:
        result.append("does not run `%s`" % short(c, 40))
    if T.get("stdout"):
        result.append('prints "%s"' % short(T["stdout"].strip(), 78))
    if T.get("nstdout"):
        result.append('prints nothing containing "%s"' % short(T["nstdout"], 30))
    if T.get("stderr"):
        result.append('stderr has "%s"' % short(T["stderr"], 40))
    for path, sub in (T.get("wrote") or {}).items():
        result.append('writes "%s" to %s' % (short(sub, 70), path))
    for path in T.get("nwrote") or []:
        result.append("writes nothing to %s" % path)
    if not result:
        result.append("completes without error")
    return "; ".join(given), "; ".join(result)


def gen_state(n):
    names = ["PENDING", "RUNNING", "SUSPENDED", "COMPLETED", "CANCELLED", "FAILED", "TIMEOUT", "NODE_FAIL", "PREEMPTED",
             "BOOT_FAIL", "DEADLINE", "OUT_OF_MEMORY"]
    return names[int(n) % 256]


JOBREC_BASE = dict(job_state=3, time_limit=120, restart_cnt=0, total_nodes=2, exit_code=0,
                   tres_fmt_alloc_str="cpu=64,mem=128G,node=2,billing=64")
BASE_ENV = {"SLURM_JOB_ID": "4242", "SLURM_JOB_USER": "alice", "SLURM_JOB_UID": "1000", "SLURM_JOB_GID": "1000",
            "SLURMD_NODENAME": "node017", "SLURM_JOB_ACCOUNT": "physics", "SLURM_JOB_PARTITION": "batch",
            "SLURM_JOB_NODELIST": "node[001-002]", "SLURM_JOB_NAME": "relax", "SLURM_JOB_WORK_DIR": "/scratch/alice/r1"}


def md_cell(s):
    return s.replace("|", "\\|").replace("\n", " ")


def slurm_entries():
    gen.load_specs()
    fails, ncase = gen.test_all()
    if fails:
        for f in fails[:20]:
            print("FAIL", f)
        sys.exit("tests failed; nothing written")
    cats = []
    for slug, (title, desc) in gen.CATS.items():
        if any(e["cat"] == slug for e in gen.REG):
            cats.append(dict(slug=slug, title=title, description=desc))
    out = []
    for e in gen.REG:
        k = e["kind"]
        kind = KIND[k]
        if k == "program":
            pname, when = gen.PROGRAMS[e["sub"]]
            label = "Slurm %s in Lua" % pname
            short_kind = pname
            where = ("This is a standalone Lua program, not a plugin script. It %s. "
                     "It talks to Slurm only through environment variables, arguments and the normal client commands." % when)
        else:
            label, short_kind, where = kind["label"], kind["short"], kind["where"]
        fname = e["slug"] + ".lua"
        # install
        if k == "program":
            conf = PROGRAM_CONF.get(e["sub"])
            if conf:
                install = ("1. Copy the script to %s, owned by root, mode 0755.\n2. Make sure `lua` is installed there (`lua -v`).\n"
                           "3. Point slurm.conf at it and run `scontrol reconfigure`:\n\n```\n%s\n```\n\n"
                           "4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes."
                           % (conf[1], conf[0] % fname))
            elif e["sub"] == "strigger":
                install = ("1. Copy the script to the controller, mode 0755, readable by `SlurmUser`.\n"
                           "2. Register it as `SlurmUser` with `strigger --set ... --program=/etc/slurm/%s` (the exact flags are in the notes below).\n"
                           "3. Confirm with `strigger --get`." % fname)
            elif e["sub"] == "NodeFeaturesHelper":
                install = ("1. Copy the script to every node, owned by root, mode 0755.\n2. Set `NodeFeaturesPlugins=node_features/helpers` in slurm.conf.\n"
                           "3. Declare the features in `helpers.conf`:\n\n```\nNodeName=node[001-064] Feature=smt_on,smt_off Helper=/etc/slurm/%s\nMutuallyExclusive=smt_on,smt_off\n```\n\n"
                           "4. Restart slurmd on the nodes and slurmctld." % fname)
            else:
                install = ("1. Copy the script somewhere on your PATH and make it executable.\n2. Run it with `lua %s` or directly.\n"
                           "3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands." % fname)
        else:
            install = INSTALL[k]
        cases = []
        for t in e["tests"]:
            cases.append(describe_case(e, gen.norm_test(e, t)))
        ncases = len(cases)
        tested = ("Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua "
                  "interface. The mock accepts only the field, option and constant names found in the Slurm %s source, so a "
                  "misspelled or read-only field fails the test. This script has %d specific case%s, listed above%s. "
                  "It has not been run on a production controller by us. Try it on a test system first." % (
                      gen.SLURM_VER, ncases, "" if ncases == 1 else "s",
                      ", plus generic smoke requests" if k in ("job_submit", "cli_filter") else ""))
        notes = list(e["caveats"])
        if k == "job_submit" and not e.get("raw"):
            if e["mod"]:
                notes.append("The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.")
            else:
                notes.append("`slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.")
        suffix = "%s script for %s with settings, install steps and test cases." % (
            "A Lua" if k == "program" else short_kind, "Slurm")
        seo = e["title"]
        tag = " (%s)" % short_kind if k != "program" else " (Slurm %s)" % short_kind
        if "slurm" not in seo.lower() and k != "program" and len(seo) + len(" - Slurm " + short_kind) <= 62:
            seo = seo + " - Slurm " + short_kind
        elif len(seo) + len(tag) <= 62 and short_kind.lower() not in seo.lower():
            seo = seo + tag
        kws = list(e.get("kw") or [])
        kws += ["slurm %s %s" % (short_kind.replace(".lua", " lua") if k != "program" else short_kind.lower() + " lua", e["title"].lower()),
                "slurm " + gen.CATS[e["cat"]][0].lower(), e["slug"].replace("-", " ")]
        out.append(dict(lib="slurm-lua", slug=e["slug"], title=e["title"], seo_title=seo,
                        description=meta_desc(e["summary"], suffix), kind_label=label, kind=k, sub=e.get("sub", ""),
                        category=e["cat"], summary=e["summary"], where=where, how=[], config=gen.cfg_table(e["cfg"]),
                        install=install, notes=notes, code=e["src"], filename=fname, cases=cases, tested=tested,
                        keywords=kws[:5], language="lua"))
    return cats, out, ncase


def catalog_entries(lib, root):
    cat = json.load(open(os.path.join(root, "catalog.json")))
    meta = cat["meta"]
    info = LIBS[lib]
    v = meta.get("verified_against", "").split(":")[0]
    v = re.sub(r"\b([0-9a-f]{12})[0-9a-f]{20,}", r"\1", v)
    v = re.sub(r",? github\.com/\S+", "", v)
    v = re.sub(r"\s*\((?:ibm\.com|\d{4}-)[^)]*\)", "", v)
    info["verified"] = v.strip()
    cats = [c for c in meta["categories"] if any(s["category"] == c["slug"] for s in cat["scripts"])]
    base = os.path.dirname(os.path.abspath(root))
    out = []
    for s in cat["scripts"]:
        path = os.path.join(base, s["file"])
        if not os.path.exists(path):
            path = os.path.join(root, s["file"])
        src = open(path).read()
        assert "endraw" not in src
        ext = os.path.splitext(path)[1].lstrip(".") or ("py" if s["language"] == "python" else "sh")
        seo = s["title"]
        if info["sched"].lower() not in seo.lower() and len(seo) + len(" - " + info["sched"] + " " + s["kind"]) <= 62:
            seo = "%s - %s %s" % (seo, info["sched"], s["kind"])
        install = s["install"].strip()
        if "```" not in install:
            install = "```\n" + install + "\n```"
        out.append(dict(lib=lib, slug=s["slug"], title=s["title"], seo_title=seo, description=s["description"],
                        kind_label="%s %s" % (info["sched"], s["kind"]) if info["sched"].lower() not in s["kind"].lower() else s["kind"],
                        kind=s["kind"], sub="", category=s["category"], summary=s["summary"], where="", how=list(s.get("how") or []),
                        config=list(s.get("config") or []), install=install, notes=list(s.get("caveats") or []), code=src,
                        filename="%s.%s" % (s["slug"], ext), cases=[], tested=s["tested"], keywords=list(s.get("keywords") or [])[:5],
                        language=s["language"], related_slugs=list(s.get("related") or [])))
    return cats, out


def related_for(e, entries, bycat, n=5):
    rel = []
    have = {e["slug"]}
    by_slug = {x["slug"]: x for x in entries}
    for s in e.get("related_slugs") or []:
        if s in by_slug and s not in have:
            rel.append(by_slug[s]); have.add(s)
    same = bycat[e["category"]]
    i = same.index(e)
    for step in range(1, len(same)):
        if len(rel) >= n - 1:
            break
        x = same[(i + step) % len(same)]
        if x["slug"] not in have:
            rel.append(x); have.add(x["slug"])
    words = set(w for w in re.findall(r"[a-z]{4,}", e["title"].lower())) - STOP
    best = None
    for x in entries:
        if x["slug"] in have or x["category"] == e["category"]:
            continue
        score = len(words & (set(re.findall(r"[a-z]{4,}", x["title"].lower())) - STOP))
        if score and (best is None or score > best[0]):
            best = (score, x)
    if best:
        rel.append(best[1])
    return rel[:n]


STOP = set("slurm jobs with from that this into every when each your their reject require block default limit".split())


def page_md(e, cats, rel, info):
    ct = next(c for c in cats if c["slug"] == e["category"])
    fm = ["---", "layout: script", "title: " + yq(e["title"]), "seo_title: " + yq(e["seo_title"]),
          "description: " + yq(e["description"]), "summary: " + yq(e["summary"]), "lib: " + e["lib"],
          "lib_title: " + yq(info["title"]), "category: " + e["category"], "category_title: " + yq(ct["title"]),
          "kind_label: " + yq(e["kind_label"]), "code_language: " + e["language"], "filename: " + yq(e["filename"]),
          "download: /assets/%s/%s" % (e["lib"], e["filename"]), "verified: " + yq(info["verified"]),
          "scheduler: " + info["sched"], 'excerpt_separator: ""', "nav_section: guides", "last_reviewed: " + TODAY,
          "keywords: " + json.dumps(e["keywords"], ensure_ascii=False), "related:"]
    for x in rel:
        fm.append("  - { slug: %s, title: %s }" % (x["slug"], yq(x["title"])))
    fm.append("---")
    b = ["{% raw %}"]
    if e["how"]:
        b.append("## What it does\n")
        b += ["- " + h for h in e["how"]]
        b.append("")
    if e["where"]:
        b.append("## Where it runs\n\n" + e["where"] + "\n")
    b.append("## The script\n")
    nlines = e["code"].count("\n")
    b.append("[Download %s](/assets/%s/%s){: .download-link} %d lines, %s.\n" % (
        e["filename"], e["lib"], e["filename"], nlines, {"lua": "Lua 5.1 to 5.4", "python": "Python 3", "bash": "Bash"}.get(e["language"], e["language"])))
    b.append("```%s\n%s```\n" % (e["language"], e["code"] if e["code"].endswith("\n") else e["code"] + "\n"))
    if e["config"]:
        b.append("## Settings\n\nEdit these at the top of the script.\n")
        b.append("| Setting | Default | Meaning |\n|---|---|---|")
        for r in e["config"]:
            b.append("| %s | %s | %s |" % (code(r["name"]), code(short(r["default"], 60)), md_cell(str(r.get("meaning") or ""))))
        b.append("")
    b.append("## Install\n\n" + e["install"] + "\n")
    if e["cases"]:
        b.append("## Checked behavior\n\nThese are the cases the script is tested against. Each row was run, not written by hand.\n")
        b.append("| Given | Result |\n|---|---|")
        for g, r in e["cases"]:
            b.append("| %s | %s |" % (md_cell(g), md_cell(r)))
        b.append("")
        b.append(e["tested"] + "\n")
    else:
        b.append("## How it was checked\n\n" + e["tested"] + "\n")
    if e["notes"]:
        b.append("## Things to know\n")
        b += ["- " + n for n in e["notes"]]
        b.append("")
    b.append("{% endraw %}")
    return "\n".join(fm) + "\n" + "\n".join(b) + "\n"


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)


def render_lib(site, lib, cats, entries, extra_intro=""):
    info = LIBS[lib]
    coll_dir = os.path.join(site, "_" + info["coll"])
    asset_dir = os.path.join(site, "assets", lib)
    hub_dir = os.path.join(site, lib)
    for d in (coll_dir, asset_dir, hub_dir):
        shutil.rmtree(d, ignore_errors=True)
    bycat = {c["slug"]: [e for e in entries if e["category"] == c["slug"]] for c in cats}
    slugs = set()
    for e in entries:
        assert e["slug"] not in slugs and e["slug"] not in bycat, "slug clash " + e["slug"]
        slugs.add(e["slug"])
        rel = related_for(e, entries, bycat)
        write(os.path.join(coll_dir, e["slug"] + ".md"), page_md(e, cats, rel, info))
        write(os.path.join(asset_dir, e["filename"]), e["code"])
    # one archive of everything
    buf = io.BytesIO()
    import gzip
    gz = gzip.GzipFile(fileobj=buf, mode="wb", mtime=0)  # fixed mtime keeps the archive byte-identical between runs
    with tarfile.open(fileobj=gz, mode="w") as tar:
        for e in sorted(entries, key=lambda x: x["slug"]):
            data = e["code"].encode()
            ti = tarfile.TarInfo("wirewalk-%s/%s/%s" % (lib, e["category"], e["filename"]))
            ti.size, ti.mode, ti.mtime = len(data), 0o644, 1798761600
            tar.addfile(ti, io.BytesIO(data))
    gz.close()
    with open(os.path.join(asset_dir, "wirewalk-%s.tar.gz" % lib), "wb") as fh:
        fh.write(buf.getvalue())
    # category hubs
    for c in cats:
        items = bycat[c["slug"]]
        fm = ["---", "layout: resource", "title: " + yq("%s: %s" % (info["sched"], c["title"].replace("cli_filter: ", "cli_filter ")) if info["sched"].lower() not in c["title"].lower() else c["title"]),
              "seo_title: " + yq(("%s %s: %d %s" % (info["sched"], c["title"].lower().replace("cli_filter: ", "cli_filter "), len(items), "scripts"))[:62]),
              "description: " + yq(meta_desc("%s %d tested %s scripts with code, settings and install steps." % (c["description"], len(items), info["sched"]), "")),
              "permalink: /%s/%s/" % (lib, c["slug"]), "parent_url: /%s/" % lib, "parent_title: " + yq(info["title"]),
              "nav_section: guides", "eyebrow: " + yq(info["title"]), "summary: " + yq(c["description"]), "no_contact: true", "---", ""]
        body = ["%d scripts. Each page has the full source, its settings, install steps and the cases it was checked against.\n" % len(items)]
        kinds = {}
        for e in items:
            kinds.setdefault(e["kind_label"], []).append(e)
        for label, group in kinds.items():
            if len(kinds) > 1:
                body.append("## %s\n" % label)
            for e in group:
                body.append("- [%s](/%s/%s/) %s" % (e["title"], lib, e["slug"], first_sentence(e["summary"])))
            body.append("")
        others = [x for x in cats if x["slug"] != c["slug"]]
        body.append("## Other categories\n")
        body.append(" · ".join("[%s](/%s/%s/)" % (x["title"], lib, x["slug"]) for x in others))
        body.append("\n[All %s](/%s/) · [Download everything (.tar.gz)](/assets/%s/wirewalk-%s.tar.gz)" % (info["title"].lower(), lib, lib, lib))
        write(os.path.join(hub_dir, c["slug"], "index.md"), "\n".join(fm) + "\n".join(body) + "\n")
    return bycat


def hub_page(site, lib, cats, entries, bycat, intro_md, extra_md=""):
    info = LIBS[lib]
    n = len(entries)
    fm = ["---", "layout: resource", "title: " + yq(info["h1"]), "seo_title: " + yq(HUB_SEO[lib] % n),
          "description: " + yq(HUB_DESC[lib] % n), "permalink: /%s/" % lib, "parent_url: /scheduler-scripts/",
          "parent_title: Scheduler script libraries", "nav_section: guides", "eyebrow: " + yq("%d scripts, one page each" % n),
          "summary: " + yq(HUB_DESC[lib] % n), "---", ""]
    b = [intro_md.strip(), ""]
    b.append('<div class="script-search"><label for="script-q">Find a script</label><input id="script-q" type="search" placeholder="for example: gpu, time limit, epilog, mail" autocomplete="off"><p class="small muted" id="script-count" aria-live="polite"></p></div>\n')
    b.append("## Browse by category\n")
    b.append('<div class="resource-grid script-cats">')
    for c in cats:
        b.append('<section class="resource-card"><h3><a href="/%s/%s/">%s</a></h3><p>%s</p><p class="small muted">%d scripts</p></section>' % (
            lib, c["slug"], c["title"], c["description"], len(bycat[c["slug"]])))
    b.append("</div>\n")
    if extra_md:
        b.append(extra_md.strip() + "\n")
    b.append("## All %d scripts\n" % n)
    b.append('<div id="script-all" markdown="0">')
    for c in cats:
        b.append('<section class="script-group"><h3 id="%s"><a href="/%s/%s/">%s</a></h3><ul>' % (c["slug"], lib, c["slug"], c["title"]))
        for e in bycat[c["slug"]]:
            b.append('<li><a href="/%s/%s/">%s</a> <span>%s</span></li>' % (lib, e["slug"], esc(e["title"]), esc(first_sentence(e["summary"]))))
        b.append("</ul></section>")
    b.append("</div>\n")
    b.append(SEARCH_JS)
    write(os.path.join(site, lib, "index.md"), "\n".join(fm) + "\n".join(b) + "\n")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


HUB_SEO = {"slurm-lua": "%d Slurm Lua scripts: job_submit, cli_filter, prolog, epilog",
           "pbs-hooks": "%d PBS hook scripts in Python: queuejob, execjob and more",
           "lsf-scripts": "%d LSF esub, elim and job control scripts"}
HUB_DESC = {
    "slurm-lua": "%d single-purpose Slurm Lua scripts: job_submit.lua and cli_filter.lua rules, jobcomp and burst buffer scripts, prologs, epilogs and health checks. Source, settings and test cases for each.",
    "pbs-hooks": "%d single-purpose Python hook scripts for OpenPBS and PBS Professional: submission checks, routing, node prologue and epilogue, periodic health checks. Source and install steps for each.",
    "lsf-scripts": "%d single-purpose scripts for IBM Spectrum LSF: esub submission checks, elim load indices, pre- and post-execution and job starters. Source and install steps for each.",
}

SEARCH_JS = """<script>
(function(){
  var q=document.getElementById('script-q'),all=document.getElementById('script-all'),count=document.getElementById('script-count');
  if(!q||!all)return;
  var items=[].slice.call(all.querySelectorAll('li')),groups=[].slice.call(all.querySelectorAll('.script-group'));
  function run(){
    var words=q.value.toLowerCase().split(/\\s+/).filter(Boolean),shown=0;
    items.forEach(function(li){
      var t=li.textContent.toLowerCase(),ok=words.every(function(w){return t.indexOf(w)>-1});
      li.hidden=!ok;if(ok)shown++;
    });
    groups.forEach(function(g){g.hidden=!g.querySelector('li:not([hidden])')});
    count.textContent=words.length?shown+' of '+items.length+' scripts match':'';
    if(words.length&&shown){all.scrollIntoView({block:'nearest'})}
  }
  q.addEventListener('input',run);
  if(location.hash.indexOf('#q=')===0){q.value=decodeURIComponent(location.hash.slice(3));run()}
})();
</script>
"""

if __name__ == "__main__":
    site = sys.argv[1]
    args = sys.argv[2:]
    pbs = args[args.index("--pbs") + 1] if "--pbs" in args else None
    lsf = args[args.index("--lsf") + 1] if "--lsf" in args else None
    import hubs
    cats, entries, ncase = slurm_entries()
    bycat = render_lib(site, "slurm-lua", cats, entries)
    hub_page(site, "slurm-lua", cats, entries, bycat, hubs.SLURM_INTRO % dict(n=len(entries), cases=ncase, ver=gen.SLURM_VER), hubs.SLURM_EXTRA)
    counts = {"slurm-lua": len(entries)}
    for lib, root, intro in (("pbs-hooks", pbs, hubs.PBS_INTRO), ("lsf-scripts", lsf, hubs.LSF_INTRO)):
        if root:
            c2, e2 = catalog_entries(lib, root)
            bc = render_lib(site, lib, c2, e2)
            hub_page(site, lib, c2, e2, bc, intro % dict(n=len(e2), ver=LIBS[lib]["verified"]))
            counts[lib] = len(e2)
    hubs.write_parent(site, counts, write, yq)
    json.dump(dict(counts=counts, slurm_cases=ncase, slurm_version=gen.SLURM_VER, generated=TODAY),
              open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "last-build.json"), "w"), indent=1)
    print("rendered", counts, "slurm cases", ncase)
