"""Run one PBS hook script against the mock pbs module and report what it did."""
import copy
import os
import shutil
import sys
import tempfile
import time as _time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "mockpbs"))
import pbs  # noqa: E402  (the mock)


def _sub(v, tmp):
    if isinstance(v, str):
        return v.replace("{tmp}", tmp)
    if isinstance(v, list):
        return [_sub(x, tmp) for x in v]
    if isinstance(v, dict):
        return {_sub(k, tmp): _sub(x, tmp) for k, x in v.items()}
    return v


def _job(d, default_id):
    d = dict(d)
    jid = d.pop("id", default_id)
    return pbs._job(jid, **d)


def _vnode(d):
    d = dict(d)
    return pbs._vnode(d.pop("name"), **d)


def _resv(d):
    d = dict(d)
    return pbs._resv(d.pop("id", "R1.pbs-server"), **d)


def run_case(script_path, default_event, case):
    tmp = tempfile.mkdtemp(prefix="pbscase_")
    case = _sub(copy.deepcopy(case), tmp)
    src = open(script_path).read()
    marker = "END CONFIG\n"
    assert marker in src, "no CONFIG block"
    over = "".join("%s = %r\n" % (k, v) for k, v in case.get("cfg", {}).items())
    for k in case.get("cfg", {}):
        assert ("\n%s = " % k) in src, "cfg override for unknown knob %s" % k
    src = src.replace(marker, marker + over, 1)
    os.makedirs(os.path.join(tmp, "bin"))
    for name, body in case.get("stubs", {}).items():
        p = os.path.join(tmp, "bin", name)
        with open(p, "w") as fh:
            fh.write("#!/bin/bash\n" + body + "\n")
        os.chmod(p, 0o755)
    for path, content in case.get("files", {}).items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(content)
    for d in case.get("dirs", []):
        os.makedirs(d, exist_ok=True)

    pbs._reset()
    evname = case.get("event", default_event.split(",")[0])
    srv = case.get("server", {})
    queues = [pbs._queue(q.pop("name"), **q) for q in
              [dict(x) for x in srv.get("queues", [])]]
    jobs = [_job(j, "1.pbs-server") for j in srv.get("jobs", [])]
    for j in jobs:
        object.__setattr__(j, "_readonly", True)
    vnodes = [_vnode(v) for v in srv.get("vnodes", [])]
    resvs = [_resv(r) for r in srv.get("resvs", [])]
    pbs._STATE["server"] = pbs._server(
        "pbs-server", queues=queues, jobs=jobs, vnodes=vnodes, resvs=resvs,
        **srv.get("attrs", {}))
    pbs._STATE["local_node"] = case.get("local_node", "node001")
    if "hook_config" in case:
        pbs.hook_config_filename = case["hook_config"]

    params = {}
    allowed = pbs._EVENT_PARAMS[evname]
    if "job" in allowed:
        jd = dict(case.get("job", {}))
        if evname == "queuejob":
            jd.setdefault("Variable_List", {"PBS_O_WORKDIR": "/home/alice/run",
                                            "PBS_O_HOST": "login001"})
            params["job"] = _job(jd, "")
        else:
            params["job"] = _job(jd, "123.pbs-server")
    if "job_o" in allowed:
        jo = _job(case.get("job_o", {}), "123.pbs-server")
        object.__setattr__(jo, "_readonly", True)
        params["job_o"] = jo
    if "resv" in allowed:
        params["resv"] = _resv(case.get("resv", {}))
    if "resv_o" in allowed:
        ro = _resv(case.get("resv_o", {}))
        object.__setattr__(ro, "_readonly", True)
        params["resv_o"] = ro
    if "src_queue" in allowed:
        params["src_queue"] = pbs._queue(case.get("src_queue", "workq"))
    if "vnode_list" in allowed:
        vl = case.get("vnodes", [{"name": pbs._STATE["local_node"]}])
        params["vnode_list"] = {v["name"]: _vnode(v) for v in vl}
    if "vnode_list_fail" in allowed:
        params["vnode_list_fail"] = {}
    if "job_list" in allowed:
        params["job_list"] = {j["id"]: _job(j, "") for j in
                              case.get("job_list", [])}
    if "resv_list" in allowed:
        params["resv_list"] = {}
    if "vnode" in allowed:
        params["vnode"] = _vnode(case.get("vnode", {"name": "node001"}))
    if "vnode_o" in allowed:
        params["vnode_o"] = _vnode(case.get("vnode_o", {"name": "node001"}))
    if "env" in allowed:
        params["env"] = pbs.pbs_env(case.get("env", {"PBS_JOBID": "123.pbs-server"}))
        params["progname"] = case.get("progname", "/bin/bash")
        params["argv"] = list(case.get("argv", ["/bin/bash"]))
    if "pid" in allowed:
        params["pid"] = case.get("pid", 4242)
    if "management" in allowed:
        m = dict(case.get("management", {}))
        attribs = [pbs._server_attribute(a["name"], a.get("resource"),
                                         a.get("value"),
                                         a.get("op", pbs.BATCH_OP_SET), 0)
                   for a in m.pop("attribs", [])]
        params["management"] = pbs._management(
            getattr(pbs, m.pop("cmd", "MGR_CMD_SET")),
            getattr(pbs, m.pop("objtype", "MGR_OBJ_SERVER")),
            m.pop("objname", "pbs-server"), attribs=attribs, **m)
    ev = pbs._event(evname, params,
                    requestor=case.get("requestor", "alice"),
                    requestor_host=case.get("requestor_host", "login001"),
                    hook_name=case.get("hook_name", "testhook"),
                    freq=case.get("freq"))
    pbs._STATE["event"] = ev

    real_time = _time.time
    old_path = os.environ["PATH"]
    os.environ["PATH"] = os.path.join(tmp, "bin") + os.pathsep + old_path
    if "now" in case:
        now = case["now"]
        _time.time = lambda: float(now)
    error = None
    try:
        exec(compile(src, script_path, "exec"), {"__name__": "__main__"})
    except SystemExit:
        pass
    except Exception:
        error = traceback.format_exc()
    finally:
        _time.time = real_time
        os.environ["PATH"] = old_path
    outcome = ev._outcome or "accept"
    log = "\n".join(m for _, m in pbs._STATE["log"])
    joblog = "\n".join("%s;%s" % x for x in pbs._STATE["joblog"])
    problems = []
    if error:
        problems.append("hook raised:\n" + error)
    if "unexpected error" in log and not case.get("expect_internal_error"):
        problems.append("hook swallowed an internal error: " + log)
    want = case["expect"]
    if outcome != want:
        problems.append("outcome %s, expected %s (msg=%r)"
                        % (outcome, want, ev._msg))
    if "match" in case:
        import re
        if not re.search(case["match"], ev._msg or "", re.I):
            problems.append("reject message %r does not match %r"
                            % (ev._msg, case["match"]))
    ns = {"e": ev, "pbs": pbs, "log": log, "joblog": joblog, "tmp": tmp,
          "os": os, "srv": pbs._STATE["server"], "st": pbs._STATE,
          "job": params.get("job"), "job_o": params.get("job_o"),
          "resv": params.get("resv"), "vnl": params.get("vnode_list"),
          "jl": params.get("job_list"), "vnode": params.get("vnode"),
          "sets": pbs._STATE["sets"],
          "read": lambda p: open(p).read() if os.path.exists(p) else ""}
    for chk in case.get("check", []):
        try:
            if not eval(chk, ns):
                problems.append("check failed: " + chk)
        except Exception as exc:
            problems.append("check raised %r: %s" % (exc, chk))
    import hashlib
    tree = []
    for dp, dn, fn in os.walk(tmp):
        for f in fn:
            fp = os.path.join(dp, f)
            try:
                with open(fp, "rb") as fh:
                    tree.append((os.path.relpath(fp, tmp),
                                 hashlib.md5(fh.read()).hexdigest()))
            except OSError:
                pass
    shutil.rmtree(tmp, ignore_errors=True)
    # signature of the path taken: outcome plus whether the hook changed
    # anything or logged anything (used to check cases cover >1 path)
    stubbed = set(os.path.join("bin", n) for n in case.get("stubs", {}))
    tree_nostub = [t for t in tree if t[0] not in stubbed]
    fs_changed = sorted(tree_nostub) != sorted(
        (k.replace(tmp + "/", ""), hashlib.md5(v.encode()).hexdigest())
        for k, v in case.get("files", {}).items())
    sig = (outcome, bool(pbs._STATE["sets"]), bool(log or joblog), fs_changed)
    return problems, sig
