"""Build tests/confirmed_pbs_api.json from a read-only OpenPBS checkout.
Usage: python3 -I tools/build_api.py /path/to/openpbs <commit>
"""
import re, sys, os, json
root, commit = sys.argv[1], sys.argv[2]
rd = lambda p: open(os.path.join(root, p)).read()
ifl = rd("src/include/pbs_ifl.h")
defs = dict(re.findall(r'#define\s+(ATTR_\w+)\s+"([^"]+)"', ifl))
for a, b in re.findall(r'#define\s+(ATTR_\w+)\s+(ATTR_\w+)', ifl):
    if b in defs:
        defs[a] = defs[b]
api = {"source": "https://github.com/openpbs/openpbs", "commit": commit}
settable = {}
for kind in ("job", "node", "queue", "resv", "svr"):
    x = rd("src/lib/Libattr/master_%s_attr_def.xml" % kind)
    names, ok = [], []
    for blk in re.findall(r"<attributes.*?</attributes>", x, re.S):
        nm = re.search(r"<member_name>(.*?)</member_name>", blk, re.S).group(1)
        fl = re.search(r"<member_at_flags>(.*?)</member_at_flags>", blk, re.S)
        flags = fl.group(1) if fl else ""
        svr = re.search(r"<SVR>(.*?)</SVR>", flags, re.S)
        flags = svr.group(1) if svr else flags
        for m in re.findall(r'ATTR_\w+', nm):
            n = defs.get(m)
            if n and n not in names:
                names.append(n)
                if re.search(r"READ_WRITE|NO_USER_SET|MGR_ONLY_SET|ATR_DFLAG_(USWR|OPWR|MGWR)", flags):
                    ok.append(n)
    key = {"job": "job_attrs", "node": "node_attrs", "queue": "queue_attrs",
           "resv": "resv_attrs", "svr": "server_attrs"}[kind]
    api[key] = names
    settable[kind] = ok
# ATTR_J and ATTR_cred override read-only in queuejob/modifyjob (C source)
api["job_hook_settable"] = sorted(set(settable["job"]) | {defs["ATTR_J"], defs["ATTR_cred"]})
api["resv_hook_settable"] = sorted(settable["resv"])
x = rd("src/lib/Libattr/master_resc_def_all.xml")
rt = {}
for blk in re.findall(r"<attributes.*?</attributes>", x, re.S):
    nm = re.search(r'<member_name>.*?"([^"]+)"', blk, re.S)
    ty = re.search(r"<member_at_type>\s*ATR_TYPE_(\w+)", blk)
    if nm and ty and not nm.group(1).startswith("|"):
        rt[nm.group(1)] = {"LONG": "long", "SIZE": "size", "FLOAT": "float",
                           "BOOL": "bool"}.get(ty.group(1), "str")
api["builtin_resources"] = sorted(rt)
api["resource_types"] = rt
c = rd("src/lib/Libpython/module_pbs_v1.c")
api["int_constants"] = sorted(set(re.findall(r'INSERT_INT_CONSTANT\("(\w+)"', c)))
internal = rd("src/lib/Libpython/pbs_python_svr_internal.c")
m = re.search(r"#define runjob_modifiable_jobattrs (.*)", internal).group(1)
api["runjob_modifiable_jobattrs"] = [defs[a] for a in re.findall(r"ATTR_\w+", m)]
base = rd("src/modules/python/pbs/v1/_base_types.py")
allnames = re.findall(r"'(\w+)'", re.search(r"__all__ = \[(.*?)\]", base, re.S).group(1))
exc = re.findall(r"^class (\w+)", rd("src/modules/python/pbs/v1/_exc_types.py"), re.M)
svr = rd("src/modules/python/pbs/v1/_svr_types.py")
modfuncs = re.findall(r"^def (\w+)", svr, re.M)
cfuncs = ["logmsg", "logjobmsg", "event", "server"]
for f in cfuncs:
    assert ('"%s"' % f) in c or ('PY_%s_METHOD' % f.upper()) in c, f
api["module_names"] = sorted(set(
    [n for n in allnames if not n.startswith("_")] + exc + cfuncs +
    [f for f in modfuncs if not f.startswith("_")] +
    ["vnode", "management", "server_attribute", "hook_config_filename",
     "pbs_conf", "REVERSE_NODE_STATE", "REVERSE_JOB_STATE",
     "REVERSE_RESV_STATE", "REVERSE_MGR_CMDS", "REVERSE_MGR_OBJS",
     "REVERSE_BATCH_OPS", "REVERSE_HOOK_EVENT"] + api["int_constants"]))
for n in ("vnode = _vnode", "management = _management", "hook_config_filename = None", "pbs_conf = "):
    assert n in svr, n
# event parameters: read from pbs_python_event_set() by hand, each name
# asserted present in the C source next to its event.
ep = {
 "queuejob": ["job"], "postqueuejob": ["job"], "modifyjob": ["job", "job_o"],
 "movejob": ["job", "src_queue"], "runjob": ["job"], "jobobit": ["job"],
 "resvsub": ["resv"], "modifyresv": ["resv", "resv_o"],
 "resv_end": ["resv"], "resv_begin": ["resv"], "resv_confirm": ["resv"],
 "management": ["management"], "modifyvnode": ["vnode", "vnode_o"],
 "provision": ["vnode", "aoe"], "periodic": ["vnode_list", "resv_list"],
 "execjob_begin": ["job", "vnode_list"],
 "execjob_prologue": ["job", "vnode_list", "vnode_list_fail"],
 "execjob_launch": ["job", "vnode_list", "vnode_list_fail", "progname", "argv", "env"],
 "execjob_epilogue": ["job", "vnode_list"], "execjob_end": ["job", "vnode_list"],
 "execjob_preterm": ["job", "vnode_list"], "execjob_abort": ["job", "vnode_list"],
 "execjob_postsuspend": ["job", "vnode_list"], "execjob_preresume": ["job", "vnode_list"],
 "execjob_resize": ["job", "vnode_list"],
 "execjob_attach": ["job", "pid", "vnode_list"],
 "exechost_periodic": ["vnode_list", "job_list"], "exechost_startup": ["vnode_list"],
}
hdr = rd("src/include/pbs_python_private.h") if os.path.exists(os.path.join(root, "src/include/pbs_python_private.h")) else ""
allh = "".join(open(os.path.join(root, "src/include", f)).read() for f in os.listdir(os.path.join(root, "src/include")) if f.endswith(".h"))
for ev, ps in ep.items():
    assert "HOOK_EVENT_" + ev.upper() in internal, ev
    for p in ps:
        assert re.search(r'#define\s+PY_EVENT_PARAM_\w+\s+"%s"' % p, allh), p
api["event_params"] = ep
api["event_fixed_attrs"] = ["type", "hook_name", "hook_type", "requestor", "requestor_host", "freq"]
api["object_methods"] = {
 "event": ["accept", "reject"],
 "job": ["rerun", "delete", "is_checkpointed", "in_ms_mom", "stdout_file", "stderr_file", "release_nodes", "id", "failed_mom_list", "succeeded_mom_list"],
 "server": ["queue", "job", "vnode", "resv", "jobs", "vnodes", "queues", "resvs", "scheduler_restart_cycle", "name"],
 "queue": ["job", "jobs", "name"], "vnode": ["extract_state_strs", "extract_state_ints", "name"],
 "resv": ["resvid"], "resource": ["keys"],
 "management": ["cmd", "objtype", "objname", "request_time", "reply_code", "reply_auxcode", "reply_choice", "reply_text", "attribs"],
 "server_attribute": ["name", "resource", "value", "op", "flags", "sisters", "extract_flags_str", "extract_flags_int", "tup"],
 "types": ["increment_chunks", "chunks", "vnode_name", "chunk_resources", "duration_str"],
}
for grp, names in api["object_methods"].items():
    for n in names:
        assert re.search(r"\b%s\b" % n, svr + base), (grp, n)
# Custom resources are NOT part of OpenPBS. They exist only so the tests can
# exercise hooks that expect a site-defined resource (qmgr -c "create resource ...").
api["test_only_custom_resources"] = {"ngpus": "long", "scratch": "size", "gpu_health": "str", "gpu_temp": "long", "load_ok": "bool", "node_power_w": "long", "local_scratch_free": "size", "lic_solver": "long", "health": "str", "gpu_model": "str", "ib_ok": "bool", "kernel_version": "str", "mem_free": "size", "job_energy_j": "float", "lustre_ok": "bool"}
rt.update(api["test_only_custom_resources"])
json.dump(api, open(os.path.join(os.path.dirname(__file__), "..", "tests", "confirmed_pbs_api.json"), "w"), indent=1, sort_keys=True)
print("ok", {k: len(v) for k, v in api.items() if isinstance(v, (list, dict))})
