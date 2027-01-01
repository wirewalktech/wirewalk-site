"""
Mock of the OpenPBS hook module `pbs` for offline testing.

Faithful to the names confirmed in the OpenPBS sources (see NOTES.md):
  src/modules/python/pbs/v1/_svr_types.py, _base_types.py, _exc_types.py
  src/lib/Libpython/module_pbs_v1.c, pbs_python_svr_internal.c
  src/lib/Libattr/master_*_attr_def.xml

It is deliberately strict:
  * reading or writing an attribute name that OpenPBS does not define raises
  * event parameters exist only for the events that really carry them
  * the per-event "what may a hook set" rules from is_attrib_val_settable()
    are enforced (movejob: queue only, runjob: short list, attach: nothing...)
It does NOT emulate scheduler behaviour. It only checks that a hook talks to
the API correctly and takes the accept/reject/modify path a test expects.
"""
import json
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "..", "confirmed_pbs_api.json")) as _f:
    _API = json.load(_f)

# ---------------------------------------------------------------- exceptions


class EventIncompatibleError(AttributeError):
    pass


class UnsetAttributeNameError(Exception):
    pass


class BadAttributeValueTypeError(Exception):
    pass


class BadAttributeValueError(Exception):
    pass


class UnsetResourceNameError(Exception):
    pass


class BadResourceValueTypeError(Exception):
    pass


class BadResourceValueError(Exception):
    pass


# ----------------------------------------------------------------- constants
for _i, _n in enumerate(_API["int_constants"]):
    globals()[_n] = _i + 1

# bit-valued constants need real bit semantics
_EVENTS = ["QUEUEJOB", "MODIFYJOB", "RESVSUB", "MOVEJOB", "RUNJOB", "PROVISION",
           "EXECJOB_BEGIN", "EXECJOB_PROLOGUE", "EXECJOB_EPILOGUE",
           "EXECJOB_END", "EXECJOB_PRETERM", "EXECJOB_LAUNCH",
           "EXECHOST_PERIODIC", "EXECHOST_STARTUP", "EXECJOB_ATTACH",
           "PERIODIC", "RESV_END", "EXECJOB_RESIZE", "EXECJOB_ABORT",
           "EXECJOB_POSTSUSPEND", "EXECJOB_PRERESUME", "MANAGEMENT",
           "MODIFYVNODE", "JOBOBIT", "RESV_BEGIN", "RESV_CONFIRM",
           "MODIFYRESV", "POSTQUEUEJOB"]
for _i, _n in enumerate(_EVENTS):
    globals()[_n] = 1 << _i
    globals()["HOOK_EVENT_" + _n] = 1 << _i
MOM_EVENTS = 0
for _n in _EVENTS:
    if _n.startswith("EXEC"):
        MOM_EVENTS |= globals()[_n]
HOOK_EVENT_MOM_EVENTS = MOM_EVENTS

_ND = ["OFFLINE", "DOWN", "DELETED", "UNRESOLVABLE", "JOBBUSY",
       "JOB_EXCLUSIVE", "BUSY", "UNKNOWN", "NEEDS_HELLOSVR", "INIT", "PROV",
       "STALE", "RESV_EXCLUSIVE", "WAIT_PROV", "SLEEP", "OFFLINE_BY_MOM",
       "MARKEDDOWN", "NEED_ADDRS", "MAINTENANCE", "NEED_CREDENTIALS"]
ND_STATE_FREE = 0
ND_FREE = 0
for _i, _n in enumerate(_ND):
    globals()["ND_STATE_" + _n] = 1 << _i
for _n in ("OFFLINE", "DOWN", "STALE", "JOBBUSY", "JOB_EXCLUSIVE",
           "RESV_EXCLUSIVE", "BUSY", "PROV", "WAIT_PROV", "UNRESOLVABLE",
           "SLEEP"):
    globals()["ND_" + _n] = globals()["ND_STATE_" + _n]
ND_STATE_VNODE_UNAVAILABLE = (ND_STATE_STALE | ND_STATE_OFFLINE |
                              ND_STATE_DOWN | ND_STATE_DELETED |
                              ND_STATE_UNKNOWN | ND_STATE_UNRESOLVABLE |
                              ND_STATE_OFFLINE_BY_MOM |
                              ND_STATE_MAINTENANCE)
REVERSE_NODE_STATE = {globals()["ND_STATE_" + n]: "ND_STATE_" + n for n in _ND}
REVERSE_JOB_STATE = {v: k for k, v in list(globals().items())
                     if k.startswith("JOB_STATE_")}
REVERSE_RESV_STATE = {v: k for k, v in list(globals().items())
                      if k.startswith("RESV_STATE_")}
REVERSE_MGR_CMDS = {v: k for k, v in list(globals().items())
                    if k.startswith("MGR_CMD_")}
REVERSE_MGR_OBJS = {v: k for k, v in list(globals().items())
                    if k.startswith("MGR_OBJ_")}
REVERSE_BATCH_OPS = {v: k for k, v in list(globals().items())
                     if k.startswith("BATCH_OP_")}
REVERSE_HOOK_EVENT = {globals()["HOOK_EVENT_" + n]: "HOOK_EVENT_" + n
                      for n in _EVENTS}

# ------------------------------------------------------------- value types


class _generic_attr(object):
    _derived_types = (str,)

    def __init__(self, value):
        self._value = None if value is None else str(value)

    def __str__(self):
        return str(self._value)

    __repr__ = __str__

    def __eq__(self, other):
        return str(self) == str(other)

    def __hash__(self):
        return hash(str(self))


def _mk(name):
    return type(name, (_generic_attr,), {})


for _n in ("email_list", "pbs_list", "acl", "place", "exec_host",
           "checkpoint", "depend", "group_list", "user_list", "path_list",
           "path", "sandbox", "keep_files", "mail_points", "staging_list",
           "range", "state_count", "license_count", "route_destinations",
           "args", "job_sort_formula", "node_group_key", "version",
           "software", "priority", "name", "project", "join_path"):
    globals()[_n] = _mk(_n)


class select(_generic_attr):
    def __init__(self, value):
        if not re.match(r"^(\d+:)?[\w.]+=[^:+]+(:[\w.]+=[^:+]+)*"
                        r"(\+(\d+:)?[\w.]+=[^:+]+(:[\w.]+=[^:+]+)*)*$|^\d+"
                        r"(\+\d+)*$", str(value)):
            raise BadAttributeValueError("bad select: %s" % (value,))
        super().__init__(value)

    def increment_chunks(self, increment_spec):
        raise NotImplementedError("mock: increment_chunks not emulated")


class hold_types(_generic_attr):
    def __init__(self, value):
        if not re.match(r"^[uospn]+$", str(value)):
            raise BadAttributeValueError("bad hold type: %s" % (value,))
        super().__init__(value)

    def __add__(self, val):
        s = ""
        for c in str(self) + str(val):
            if c not in s:
                s += c
        return hold_types(s)

    def __sub__(self, val):
        s = "".join(c for c in str(self) if c not in str(val))
        return hold_types(s or "n")


class pbs_bool(_generic_attr):
    def __init__(self, value):
        if value in ("true", "True", "TRUE", "t", "T", "y", "1", 1, True):
            v = 1
        elif value in ("false", "False", "FALSE", "f", "F", "n", "0", 0,
                       False):
            v = 0
        else:
            raise BadAttributeValueError("bad bool: %s" % (value,))
        super().__init__(v)

    def __bool__(self):
        return int(str(self)) == 1

    def __int__(self):
        return int(str(self))


class pbs_int(int):
    pass


class pbs_str(str):
    pass


class pbs_float(float):
    pass


class job_state(int):
    pass


class vnode_state(int):
    def __add__(self, val):
        return vnode_state(self | val)

    def __sub__(self, val):
        return vnode_state(self & ~val)


class vnode_sharing(int):
    pass


class vnode_ntype(int):
    pass


class duration(int):
    """pbs.duration([[H:]M:]S[.ms]) or pbs.duration(int); int subclass."""

    def __new__(cls, value):
        s = str(value)
        m = re.match(r"^(?:(?:(\d+):)?(\d+):)?(\d+)(?:\.\d+)?$", s)
        if not m:
            raise BadAttributeValueError("bad duration: %s" % (value,))
        h, mi, sec = (int(x) if x else 0 for x in m.groups())
        return int.__new__(cls, h * 3600 + mi * 60 + sec)

    def __init__(self, value):
        self.duration_str = str(value)

    def __str__(self):
        return self.duration_str


_SZ = {"b": 1, "kb": 1024, "mb": 1024 ** 2, "gb": 1024 ** 3,
       "tb": 1024 ** 4, "pb": 1024 ** 5}


def _to_bytes(v):
    if isinstance(v, size):
        return v._bytes
    if isinstance(v, int):
        return v
    m = re.match(r"^(\d+)\s*([kmgtp]?)([bw]?)$", str(v).strip().lower())
    if not m:
        raise BadAttributeValueError("bad size: %s" % (v,))
    mult = _SZ[(m.group(2) + "b")]
    if m.group(3) == "w":
        mult *= 8
    return int(m.group(1)) * mult


class size(object):
    """pbs.size(int) or pbs.size("10gb"); comparable, supports + and -."""

    def __init__(self, value):
        self._bytes = _to_bytes(value)
        self._str = str(value) if not isinstance(value, int) else "%db" % value

    def __str__(self):
        return self._str

    __repr__ = __str__

    def __lt__(self, o):
        return self._bytes < _to_bytes(o)

    def __le__(self, o):
        return self._bytes <= _to_bytes(o)

    def __gt__(self, o):
        return self._bytes > _to_bytes(o)

    def __ge__(self, o):
        return self._bytes >= _to_bytes(o)

    def __eq__(self, o):
        try:
            return self._bytes == _to_bytes(o)
        except Exception:
            return False

    def __ne__(self, o):
        return not self.__eq__(o)

    def __hash__(self):
        return hash(self._bytes)

    def __add__(self, o):
        return size("%dkb" % ((self._bytes + _to_bytes(o)) // 1024))

    def __sub__(self, o):
        return size("%dkb" % ((self._bytes - _to_bytes(o)) // 1024))


def size_to_kbytes(sz):
    return _to_bytes(sz) // 1024


class pbs_env(dict):
    _attributes_readonly = ['PBS_ENVIRONMENT', 'PBS_JOBDIR', 'PBS_JOBID',
                            'PBS_JOBNAME', 'PBS_NODEFILE', 'TMPDIR',
                            'PBS_O_HOME', 'PBS_O_HOST', 'PBS_O_LANG',
                            'PBS_O_LOGNAME', 'PBS_O_MAIL', 'PBS_O_PATH',
                            'PBS_O_QUEUE', 'PBS_O_SHELL', 'PBS_O_SYSTEM',
                            'PBS_O_TZ', 'PBS_O_WORKDIR', 'PBS_QUEUE']

    def __init__(self, value=None, generic=False):
        self._generic = generic
        ev = {}
        if isinstance(value, str):
            for v in value.split(","):
                e = v.split("=", 1)
                if len(e) == 2:
                    ev[e[0]] = e[1]
        elif value:
            ev = dict(value)
        dict.__init__(self, ev)
        self._armed = True

    def __setitem__(self, k, v):
        if getattr(self, "_armed", False) and not self._generic and \
                k in pbs_env._attributes_readonly:
            raise BadAttributeValueError(
                "env variable '%s' is readonly" % (k,))
        _note_set("env", k)
        dict.__setitem__(self, k, v)

    def __str__(self):
        return ",".join("%s=%s" % (k, v) for k, v in self.items()
                        if v is not None)


# ------------------------------------------------------------- resources
_RESC_TYPES = dict(_API["resource_types"])
_TIME_RESC = ("cput", "walltime", "pcput", "soft_walltime", "min_walltime",
              "max_walltime")


def _coerce_resc(name, value):
    if value is None:
        return None
    t = _RESC_TYPES.get(name)
    if t is None:
        raise UnsetResourceNameError(
            "resource attribute '%s' not found" % (name,))
    if isinstance(value, str) and value.startswith("@"):
        return value
    if name in _TIME_RESC:
        return value if isinstance(value, duration) else duration(value)
    if name == "select":
        return value if isinstance(value, select) else select(value)
    if name == "place":
        return value if isinstance(value, place) else place(value)  # noqa
    if t == "size":
        return value if isinstance(value, size) else size(value)
    if t == "long":
        return pbs_int(int(value))
    if t == "float":
        return pbs_float(float(value))
    if t == "bool":
        return value if isinstance(value, pbs_bool) else pbs_bool(value)
    return str(value)


class pbs_resource(object):
    """Resource_List / resources_used / resources_available container."""

    def __init__(self, name, owner=None, values=None):
        object.__setattr__(self, "_name", name)
        object.__setattr__(self, "_owner", owner)
        object.__setattr__(self, "_vals", {})
        for k, v in (values or {}).items():
            self._vals[k] = _coerce_resc(k, v)

    def _check(self, k):
        if k not in _RESC_TYPES:
            # real module: getattr on an undefined resource -> AttributeError
            raise AttributeError(
                "resource '%s' is not defined on this server (mock)" % (k,))

    def __getitem__(self, k):
        self._check(k)
        return self._vals.get(k)

    def __getattr__(self, k):
        if k.startswith("_"):
            raise AttributeError(k)
        return self[k]

    def __setitem__(self, k, v):
        if k not in _RESC_TYPES:
            raise UnsetResourceNameError(
                "resource attribute '%s' not found" % (k,))
        _check_settable(self._owner, self._name, k)
        self._vals[k] = _coerce_resc(k, v)
        _note_set(self._name, k)

    def __setattr__(self, k, v):
        self[k] = v

    def __contains__(self, k):
        return k in _RESC_TYPES

    def keys(self):
        return [k for k, v in self._vals.items() if v is not None]

    def __str__(self):
        return ",".join("%s=%s" % (k, v) for k, v in self._vals.items()
                        if v is not None)


# ------------------------------------------------------------- objects
_STATE = {"event": None, "server": None, "log": [], "joblog": [],
          "sets": [], "local_node": "node001", "reboot": None,
          "restart_cycle": 0}


def _note_set(what, name):
    _STATE["sets"].append((what, name))


def _evname():
    ev = _STATE["event"]
    return ev._evname if ev is not None else None


_JOB_ATTRS = set(_API["job_attrs"]) | {"id", "failed_mom_list",
                                       "succeeded_mom_list"}
_JOB_HOOK_SET = set(_API["job_hook_settable"])
_RESV_ATTRS = set(_API["resv_attrs"]) | {"resvid"}
_RESV_HOOK_SET = set(_API["resv_hook_settable"])
_VNODE_ATTRS = set(_API["node_attrs"]) | {"name"}
_QUEUE_ATTRS = set(_API["queue_attrs"]) | {"name"}
_SERVER_ATTRS = set(_API["server_attrs"]) | {"name"}
_RUNJOB_OK = set(_API["runjob_modifiable_jobattrs"])
_RESC_ATTRS = ("Resource_List", "resources_used", "resources_available",
               "resources_assigned", "resources_default", "resources_max",
               "resources_min", "resources_released")


def _check_settable(owner, attr, resource=None):
    """Mirror of is_attrib_val_settable() for the cases hooks hit."""
    ev = _evname()
    if owner is None or ev is None or getattr(owner, "_loading", False):
        return
    if getattr(owner, "_readonly", False):
        raise BadAttributeValueError(
            "%s attribute '%s' is readonly" % (type(owner).__name__, attr))
    kind = type(owner).__name__
    if ev in ("queuejob", "modifyjob", "postqueuejob"):
        if kind != "_job":
            raise AssertionError(
                "Can only set job,resource attributes under %s event." % ev)
        if ev == "queuejob" and attr == "queue":
            return
        if attr not in _JOB_HOOK_SET:
            raise BadAttributeValueError(
                "job attribute '%s' is readonly" % (attr,))
    elif ev == "movejob":
        if kind != "_job" or attr != "queue":
            raise AssertionError("Can only set job's 'queue' attribute under "
                                 "MOVEJOB event - got <%s>" % (attr,))
    elif ev == "runjob":
        if kind == "_job" and attr in _RUNJOB_OK:
            return
        if kind == "_vnode" and attr == "state":
            return
        raise AssertionError("Can only set job's (%s) attribute, or a "
                             "vnode's (state) attribute under RUNJOB event "
                             "- got <%s>" % ("|".join(sorted(_RUNJOB_OK)),
                                             attr))
    elif ev in ("resvsub", "modifyresv"):
        if kind != "_resv":
            raise AssertionError(
                "Can only set resv attributes under %s event." % ev)
        if attr not in _RESV_HOOK_SET:
            raise BadAttributeValueError(
                "resv attribute '%s' is readonly" % (attr,))
    elif ev in ("execjob_attach", "execjob_resize"):
        raise AssertionError("nothing is settable inside an %s hook!" % ev)
    elif ev in ("periodic", "exechost_startup"):
        if kind != "_vnode":
            raise AssertionError(
                "Can only set node,resource attributes under %s event." % ev)
    elif ev == "exechost_periodic":
        if kind not in ("_vnode", "_job"):
            raise AssertionError("Can only set node,resource,job attributes "
                                 "under exechost_periodic event.")
    elif ev in ("management", "jobobit", "modifyvnode", "resv_end",
                "resv_begin", "resv_confirm", "provision"):
        raise AssertionError("nothing is settable under %s event (mock)" % ev)


def _coerce_attr(kind, name, value):
    if value is None:
        return None
    if name == "queue" and isinstance(value, str) and value != "":
        return _queue(value)
    if name == "Hold_Types" and not isinstance(value, hold_types):
        return hold_types(value)
    if name in ("interactive", "block", "Priority", "run_count",
                "Exit_status", "Execution_Time", "ctime", "qtime", "stime",
                "mtime", "etime", "session_id", "substate", "array_index",
                "reserve_start", "reserve_end", "reserve_count",
                "reserve_index", "reserve_state", "pcpus",
                "last_state_change_time", "last_used_time", "max_run_subjobs",
                "total_jobs", "max_running", "max_array_size"):
        return pbs_int(int(value))
    if name in ("reserve_duration", "eligible_time"):
        return value if isinstance(value, duration) else duration(value)
    if name in ("Rerunable", "array", "enabled", "started", "resv_enable",
                "from_route_only", "scheduling", "topjob_ineligible"):
        return value if isinstance(value, pbs_bool) else pbs_bool(value)
    if name == "job_state" and isinstance(value, str):
        return job_state(globals()["JOB_STATE_" + {
            "T": "TRANSIT", "Q": "QUEUED", "H": "HELD", "W": "WAITING",
            "R": "RUNNING", "E": "EXITING", "X": "EXPIRED", "B": "BEGUN",
            "S": "SUSPEND", "U": "SUSPEND_USERACTIVE", "M": "MOVED",
            "F": "FINISHED"}[value]])
    if name == "state" and kind == "_vnode":
        return vnode_state(int(value))
    if name == "exec_vnode" and isinstance(value, str):
        return exec_vnode(value)
    return value


class _pbsobj(object):
    _ATTRS = set()
    _idname = "name"

    def __init__(self, ident, **attrs):
        object.__setattr__(self, "_loading", True)
        object.__setattr__(self, "_readonly", False)
        object.__setattr__(self, "_a", {})
        object.__setattr__(self, "_hook_set", [])
        self._a[self._idname] = ident
        for k, v in attrs.items():
            setattr(self, k, v)
        object.__setattr__(self, "_loading", False)

    def __str__(self):
        return str(self._a[self._idname])

    def __getattr__(self, k):
        if k.startswith("_"):
            raise AttributeError(k)
        if k not in self._ATTRS:
            raise AttributeError("%s attribute '%s' not found (mock: not in "
                                 "the confirmed OpenPBS attribute list)"
                                 % (type(self).__name__, k))
        if k in _RESC_ATTRS:
            if k not in self._a:
                self._a[k] = pbs_resource(k, self)
            return self._a[k]
        return self._a.get(k)

    def __setattr__(self, k, v):
        if k not in self._ATTRS:
            raise UnsetAttributeNameError(
                "%s attribute '%s' not found" % (type(self).__name__, k))
        if k in _RESC_ATTRS:
            if self._loading and isinstance(v, dict):
                self._a[k] = pbs_resource(k, self, v)
                return
            raise AssertionError(
                "can't set the head resource '%s' directly" % (k,))
        if k == "Variable_List":
            if self._loading:
                self._a[k] = v if isinstance(v, pbs_env) or v is None \
                    else pbs_env(v)
                return
            raise BadAttributeValueError(
                "attribute '%s' cannot be directly set." % (k,))
        if k in (self._idname,) and not self._loading:
            raise BadAttributeValueError("attribute '%s' is readonly" % (k,))
        _check_settable(self, k)
        self._a[k] = _coerce_attr(type(self).__name__, k, v)
        if not self._loading:
            self._hook_set.append(k)
            _note_set(type(self).__name__, k)


class _job(_pbsobj):
    _ATTRS = _JOB_ATTRS
    _idname = "id"

    def __init__(self, ident, **attrs):
        flags = {}
        for f in ("_ms", "_ckpt", "_stdout", "_stderr"):
            flags[f] = attrs.pop(f, None)
        super().__init__(ident, **attrs)
        object.__setattr__(self, "_rerun", False)
        object.__setattr__(self, "_delete", False)
        object.__setattr__(self, "_flags", flags)

    def _mom_only(self, what):
        ev = _STATE["event"]
        if ev is None or (ev.type & MOM_EVENTS) == 0:
            raise NotImplementedError("%s(): only for mom hooks" % what)

    def rerun(self):
        self._mom_only("rerun")
        object.__setattr__(self, "_rerun", True)

    def delete(self):
        self._mom_only("delete")
        object.__setattr__(self, "_delete", True)

    def is_checkpointed(self):
        return bool(self._flags["_ckpt"])

    def in_ms_mom(self):
        return self._flags["_ms"] is not False

    def stdout_file(self):
        return self._flags["_stdout"]

    def stderr_file(self):
        return self._flags["_stderr"]

    def release_nodes(self, node_list=None, keep_select=None):
        return None


class _vnode(_pbsobj):
    _ATTRS = _VNODE_ATTRS

    def extract_state_strs(self):
        st = int(self.state or 0)
        if st == 0:
            return ["ND_STATE_FREE"]
        return [v for m, v in sorted(REVERSE_NODE_STATE.items()) if st & m]

    def extract_state_ints(self):
        st = int(self.state or 0)
        if st == 0:
            return [0]
        return [m for m, v in sorted(REVERSE_NODE_STATE.items()) if st & m]


vnode = _vnode


class _resv(_pbsobj):
    _ATTRS = _RESV_ATTRS
    _idname = "resvid"


class _queue(_pbsobj):
    _ATTRS = _QUEUE_ATTRS

    def __init__(self, ident, **attrs):
        super().__init__(ident, **attrs)
        object.__setattr__(self, "_readonly", True)

    def job(self, jobid):
        j = _STATE["server"].job(jobid)
        if j is not None and str(j.queue) == str(self):
            return j
        return None

    def jobs(self):
        return iter([j for j in _STATE["server"]._jobs
                     if str(j.queue) == str(self)])


class _server(_pbsobj):
    _ATTRS = _SERVER_ATTRS

    def __init__(self, ident, queues=(), jobs=(), vnodes=(), resvs=(),
                 **attrs):
        super().__init__(ident, **attrs)
        object.__setattr__(self, "_queues", list(queues))
        object.__setattr__(self, "_jobs", list(jobs))
        object.__setattr__(self, "_vnodes", list(vnodes))
        object.__setattr__(self, "_resvs", list(resvs))
        object.__setattr__(self, "_readonly", True)

    def queue(self, qname):
        if qname.find("@") != -1:
            raise AssertionError(
                "Got '%s', please specify a queue name only (no @)" % (qname,))
        for q in self._queues:
            if str(q) == qname:
                return q
        return None

    def job(self, jobid):
        for j in self._jobs:
            if str(j) == jobid or str(j).split(".")[0] == jobid:
                return j
        return None

    def vnode(self, vname):
        for v in self._vnodes:
            if str(v) == vname:
                return v
        return None

    def resv(self, resvid):
        for r in self._resvs:
            if str(r) == resvid:
                return r
        return None

    def jobs(self):
        return iter(list(self._jobs))

    def vnodes(self):
        return iter(list(self._vnodes))

    def queues(self):
        return iter(list(self._queues))

    def resvs(self):
        return iter(list(self._resvs))

    def scheduler_restart_cycle(self):
        _STATE["restart_cycle"] += 1


class vchunk(object):
    def __init__(self, achunk):
        self.vnode_name = None
        self.chunk_resources = pbs_resource("Resource_List")
        for c in achunk.split(":"):
            if "=" not in c:
                self.vnode_name = c
            else:
                k, v = c.split("=", 1)
                self.chunk_resources._vals[k] = _coerce_resc(k, v)


class exec_vnode(_generic_attr):
    def __init__(self, value):
        super().__init__(value)
        self.chunks = [vchunk(v.strip("(").strip(")"))
                       for v in str(value).split("+")]


class _server_attribute(object):
    def __init__(self, name, resource, value, op, flags):
        self.name = name
        self.resource = resource
        self.value = value
        self.op = op
        self.flags = flags
        self.sisters = []

    def __str__(self):
        return "name=%s:resource=%s:value=%s:op=%s:flags=%s:sisters=%s" % (
            self.name, self.resource, self.value, self.op, self.flags,
            self.sisters)


server_attribute = _server_attribute


class _management(object):
    def __init__(self, cmd, objtype, objname, request_time=0, reply_code=0,
                 reply_auxcode=0, reply_choice=0, reply_text="",
                 attribs=None):
        d = self.__dict__
        d.update(cmd=cmd, objtype=objtype, objname=objname,
                 request_time=request_time, reply_code=reply_code,
                 reply_auxcode=reply_auxcode, reply_choice=reply_choice,
                 reply_text=reply_text, attribs=attribs or [])

    def __setattr__(self, k, v):
        raise BadAttributeValueError(
            "'%s' attribute in the management object is readonly" % (k,))

    def __str__(self):
        return "%s:%s:%s" % (REVERSE_MGR_CMDS.get(self.cmd, self.cmd),
                             REVERSE_MGR_OBJS.get(self.objtype, self.objtype),
                             self.objname)


management = _management

_EVENT_PARAMS = _API["event_params"]
_EVENT_FIXED = ("type", "hook_name", "hook_type", "requestor",
                "requestor_host", "freq")


class _event(object):
    def __init__(self, evname, params, requestor="alice",
                 requestor_host="login001", hook_name="testhook", freq=None):
        d = self.__dict__
        d["_evname"] = evname
        d["type"] = globals()[evname.upper()]
        d["hook_name"] = hook_name
        d["hook_type"] = "site"
        d["requestor"] = requestor
        d["requestor_host"] = requestor_host
        d["freq"] = freq
        allowed = _EVENT_PARAMS[evname]
        for k in params:
            if k not in allowed:
                raise RuntimeError("test bug: %s has no param %s" % (evname, k))
        d["_param"] = {k: params.get(k) for k in allowed}
        d["_outcome"] = None
        d["_msg"] = None

    def accept(self, ecode=0):
        self.__dict__["_outcome"] = "accept"
        raise SystemExit(str(ecode))

    def reject(self, emsg="", ecode=255):
        self.__dict__["_outcome"] = "reject"
        self.__dict__["_msg"] = emsg
        raise SystemExit(str(ecode))

    def __getattr__(self, key):
        if key.startswith("_"):
            raise AttributeError(key)
        try:
            return self.__dict__["_param"][key]
        except KeyError:
            raise EventIncompatibleError(
                '"%s" not found in self._param (event %s)'
                % (key, self._evname))

    def __setattr__(self, name, value):
        if name in self._param:
            if name in ("progname", "argv", "env"):
                self._param[name] = value
                _note_set("event", name)
                return
            raise BadAttributeValueError(
                "event attribute '%s' is readonly" % (name,))
        if name in _EVENT_FIXED:
            raise BadAttributeValueError(
                "event attribute '%s' is readonly" % (name,))
        raise UnsetAttributeNameError(
            "event attribute '%s' not found" % (name,))


# ------------------------------------------------------------- module funcs
hook_config_filename = None
pbs_conf = {"PBS_HOME": "/var/spool/pbs", "PBS_EXEC": "/opt/pbs",
            "PBS_SERVER": "pbs-server"}


def get_pbs_conf():
    return pbs_conf


def event():
    return _STATE["event"]


def server():
    return _STATE["server"]


def logmsg(level, msg):
    if not isinstance(level, int):
        raise TypeError("logmsg level must be a pbs.LOG_*/EVENT_* constant")
    _STATE["log"].append((level, str(msg)))


def logjobmsg(jobid, msg):
    if not isinstance(jobid, str) or not jobid:
        raise TypeError("logjobmsg needs a non-empty job id string")
    _STATE["joblog"].append((jobid, str(msg)))


def get_local_nodename():
    return _STATE["local_node"]


def reboot(reboot_cmd=""):
    ev = _STATE["event"]
    if ev is None or (ev.type & MOM_EVENTS) == 0:
        raise NotImplementedError("reboot(): only for mom hooks")
    _STATE["reboot"] = reboot_cmd
    raise SystemExit


def _reset():
    _STATE.update(event=None, server=None, log=[], joblog=[], sets=[],
                  local_node="node001", reboot=None, restart_cycle=0)
    global hook_config_filename
    hook_config_filename = None
