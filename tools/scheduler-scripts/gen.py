#!/usr/bin/env python3
"""Slurm Lua script library: spec registry, Lua file builder and test harness.

Specs live in specs/*.py and call J/C/JC/BB/P. Every script is built into a
standalone file and exercised under Lua 5.1 and 5.4 against mock.lua, whose
field lists come from api.json (extracted from Slurm source).
"""
import glob, json, os, re, sys, textwrap, time

os.environ["TZ"] = "UTC"  # time-of-day test cases are written in UTC
time.tzset()

HERE = os.path.dirname(os.path.abspath(__file__))
API = json.load(open(os.path.join(HERE, "api.json")))
SLURM_VER = "26.11.2"
BASE_URL = "https://www.wirewalk.com/slurm-lua/"
REG = []
SEEN = set()

CATS = {}  # slug -> (title, description)


def cat(slug, title, desc):
    CATS[slug] = (title, desc)


def _add(kind, slug, title, c, summary, **kw):
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug), slug
    assert slug not in SEEN, "duplicate slug " + slug
    assert c in CATS, "unknown category %s for %s" % (c, slug)
    assert len(title) <= 62, "title too long (%d): %s" % (len(title), title)
    SEEN.add(slug)
    e = dict(kind=kind, slug=slug, title=title, cat=c, summary=" ".join(summary.split()), **kw)
    REG.append(e)
    return e


def J(slug, title, c, summary, body, cfg="", tests=(), mod=None, caveats=(), pre="", kw=(), raw=False):
    return _add("job_submit", slug, title, c, summary, body=body, cfg=cfg, tests=list(tests),
                mod=mod, caveats=list(caveats), pre=pre, kw=list(kw), raw=raw)


def src_of(slug):
    for e in REG:
        if e["slug"] == slug:
            e["src"] = e.get("src") or build(e)
            return e["src"]
    raise KeyError(slug)


def C(slug, title, c, summary, pre_submit="", defaults="", post="", cfg="", tests=(), caveats=(), pre="", kw=()):
    return _add("cli_filter", slug, title, c, summary, pre_submit=pre_submit, defaults=defaults, post=post,
                cfg=cfg, tests=list(tests), caveats=list(caveats), pre=pre, kw=list(kw))


def JC(slug, title, c, summary, body, cfg="", tests=(), caveats=(), pre="", kw=()):
    return _add("jobcomp", slug, title, c, summary, body=body, cfg=cfg, tests=list(tests),
                caveats=list(caveats), pre=pre, kw=list(kw))


def BB(slug, title, c, summary, funcs, cfg="", tests=(), caveats=(), pre="", kw=()):
    return _add("burst_buffer", slug, title, c, summary, funcs=funcs, cfg=cfg, tests=list(tests),
                caveats=list(caveats), pre=pre, kw=list(kw))


def P(slug, title, c, sub, summary, body, cfg="", tests=(), caveats=(), pre="", kw=()):
    assert sub in PROGRAMS, sub
    return _add("program", slug, title, c, summary, sub=sub, body=body, cfg=cfg, tests=list(tests),
                caveats=list(caveats), pre=pre, kw=list(kw))


# ---------------------------------------------------------------- helpers
# name -> Lua source. Included in a script only when the script calls it.
H = {}
HORDER = []


def helper(name, src):
    H[name] = textwrap.dedent(src).strip("\n")
    HORDER.append(name)


helper("reject", """
    -- Tell the user why, then fail the request.
    local function reject(fmt, ...)
      slurm.log_user("%s", string.format(fmt, ...))
      return slurm.ERROR
    end""")
helper("reject_with", """
    -- Fail with a specific Slurm error code and a message for the user.
    local function reject_with(code, fmt, ...)
      slurm.log_user("%s", string.format(fmt, ...))
      return code
    end""")
helper("note", """
    -- Message shown to the submitting user; the job is still accepted.
    local function note(fmt, ...)
      slurm.log_user("%s", string.format(fmt, ...))
    end""")
helper("info", """
    -- Line in the slurmctld log.
    local function info(fmt, ...)
      slurm.log_info("%s", string.format(fmt, ...))
    end""")
helper("has_bit", """
    -- Portable bit test (works on Lua 5.1 through 5.4). bit is a power of two.
    local function has_bit(value, bit)
      return math.floor(value / bit) % 2 == 1
    end""")
helper("set_bit", """
    local function set_bit(value, bit)
      if math.floor(value / bit) % 2 == 1 then return value end
      return value + bit
    end""")
helper("clear_bit", """
    local function clear_bit(value, bit)
      if math.floor(value / bit) % 2 == 1 then return value - bit end
      return value
    end""")
helper("split", """
    -- Split "a,b,c" into { "a", "b", "c" }.
    local function split(str, sep)
      local out = {}
      if str == nil then return out end
      for item in string.gmatch(str, "[^" .. (sep or ",") .. "]+") do
        out[#out + 1] = item
      end
      return out
    end""")
helper("contains", """
    local function contains(list, value)
      for _, v in ipairs(list) do
        if v == value then return true end
      end
      return false
    end""")
helper("is_batch", """
    -- sbatch jobs carry a script; salloc and srun allocations do not.
    local function is_batch(job_desc)
      return job_desc.script ~= nil and job_desc.script ~= ""
    end""")
helper("gpus_in", """
    -- Count GPUs in one TRES string such as "gres/gpu:2" or "gres/gpu:a100:4,gres/tmp:1".
    local function gpus_in(tres)
      local total = 0
      if tres == nil then return 0 end
      for item in string.gmatch(tres, "[^,]+") do
        if item:match("^gres/gpu") or item:match("^gpu") then
          total = total + (tonumber(item:match("[:=](%d+)$")) or 1)
        end
      end
      return total
    end""")
helper("gpu_count", """
    -- GPUs requested per node, per job, per task or per socket, whichever the
    -- user used. Returns 0 for a CPU-only job. The figure is per unit, not a
    -- job total.
    local function gpu_count(job_desc)
      return math.max(gpus_in(job_desc.tres_per_node), gpus_in(job_desc.tres_per_job),
                      gpus_in(job_desc.tres_per_task), gpus_in(job_desc.tres_per_socket))
    end""")
helper("gpu_type", """
    -- GPU model named in the request ("a100" in "gres/gpu:a100:2"), or nil.
    local function gpu_type(job_desc)
      local fields = { job_desc.tres_per_node, job_desc.tres_per_job,
                       job_desc.tres_per_task, job_desc.tres_per_socket }
      for i = 1, 4 do
        local tres = fields[i]
        if tres ~= nil then
          for item in string.gmatch(tres, "[^,]+") do
            local t = item:match("^gres/gpu:([%a_][%w_%-]*)") or item:match("^gpu:([%a_][%w_%-]*)")
            if t then return t end
          end
        end
      end
      return nil
    end""")
helper("time_set", """
    local function time_set(job_desc)
      return job_desc.time_limit ~= nil and job_desc.time_limit ~= slurm.NO_VAL
    end""")
helper("num_set", """
    -- True when a numeric job_desc field holds a real value rather than one
    -- of Slurm's "not set" markers.
    local function num_set(v)
      return v ~= nil and v ~= slurm.NO_VAL and v ~= slurm.NO_VAL16 and v ~= slurm.NO_VAL64
    end""")
helper("task_count", """
    -- Tasks requested, defaulting to 1 when --ntasks was not given.
    local function task_count(job_desc)
      local n = job_desc.num_tasks
      if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
      return n
    end""")
helper("cpu_count", """
    -- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
    -- and ntasks * cpus-per-task.
    local function cpu_count(job_desc)
      local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
      if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
      if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
      if minc == nil or minc == slurm.NO_VAL then minc = 1 end
      return math.max(minc, tasks * cpt)
    end""")
helper("node_count", """
    -- Minimum node count requested, defaulting to 1.
    local function node_count(job_desc)
      local n = job_desc.min_nodes
      if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
      return n
    end""")
helper("partitions_of", """
    -- Partitions named in the request as a list. Empty when the user named none.
    local function partitions_of(job_desc)
      local out = {}
      if job_desc.partition == nil then return out end
      for name in string.gmatch(job_desc.partition, "[^,]+") do
        out[#out + 1] = name
      end
      return out
    end""")
helper("default_partition", """
    -- Name of the cluster default partition as seen by this user, or nil.
    local function default_partition(part_list)
      for name, part in pairs(part_list) do
        if part.flag_default == 1 then return name end
      end
      return nil
    end""")
helper("in_partition", """
    -- True when the request names the given partition (alone or in a list).
    local function in_partition(job_desc, wanted)
      if job_desc.partition == nil then return false end
      for name in string.gmatch(job_desc.partition, "[^,]+") do
        if name == wanted then return true end
      end
      return false
    end""")
helper("add_feature", """
    -- AND a node feature onto whatever constraint the user already gave.
    local function add_feature(job_desc, feature)
      if job_desc.features == nil or job_desc.features == "" then
        job_desc.features = feature
      elseif not string.find("&" .. job_desc.features .. "&", "&" .. feature .. "&", 1, true) then
        job_desc.features = "(" .. job_desc.features .. ")&" .. feature
      end
    end""")
helper("script_lines", """
    -- Iterate over the lines of the batch script.
    local function script_lines(job_desc)
      return string.gmatch(job_desc.script or "", "[^\\r\\n]+")
    end""")
helper("read_list", """
    -- Read a one-entry-per-line file into a set. Blank lines and # comments are
    -- skipped. Returns nil when the file cannot be opened.
    local function read_list(path)
      local fh = io.open(path, "r")
      if fh == nil then return nil end
      local set = {}
      for line in fh:lines() do
        local item = line:match("^%s*([^#%s]+)")
        if item then set[item] = true end
      end
      fh:close()
      return set
    end""")
helper("mem_mb", """
    -- Memory request in MB as (amount, per_cpu). Returns nil when no memory
    -- was requested.
    local function mem_mb(job_desc)
      local per_cpu = job_desc.min_mem_per_cpu
      if per_cpu ~= nil and per_cpu ~= slurm.NO_VAL64 then return per_cpu, true end
      local per_node = job_desc.min_mem_per_node
      if per_node ~= nil and per_node ~= slurm.NO_VAL64 then return per_node, false end
      return nil
    end""")
helper("hold", """
    -- Submit the job held (priority 0) so an administrator has to release it.
    local function hold(job_desc)
      job_desc.priority = 0
    end""")
helper("is_admin_uid", """
    -- root and the listed service accounts skip the policy.
    local function is_admin_uid(uid)
      if uid == 0 then return true end
      for _, id in ipairs(ADMIN_UIDS or {}) do
        if id == uid then return true end
      end
      return false
    end""")
helper("fmt_time", """
    -- Minutes as D-HH:MM for messages.
    local function fmt_time(mins)
      local d = math.floor(mins / 1440)
      local h = math.floor((mins % 1440) / 60)
      local m = math.floor(mins % 60)
      return string.format("%d-%02d:%02d", d, h, m)
    end""")
helper("array_size", """
    -- Task count and throttle of an array spec such as "0-999%50" or "1,5,9-20:2".
    -- Returns nil when the spec cannot be parsed.
    local function array_size(spec)
      if spec == nil then return nil end
      local body, throttle = spec:match("^([^%%]+)%%(%d+)$")
      if not body then body = spec end
      local count = 0
      for part in string.gmatch(body, "[^,]+") do
        local lo, hi, step = part:match("^(%d+)%-(%d+):(%d+)$")
        if not lo then lo, hi = part:match("^(%d+)%-(%d+)$") end
        if lo then
          step = tonumber(step) or 1
          if step < 1 or tonumber(hi) < tonumber(lo) then return nil end
          count = count + math.floor((tonumber(hi) - tonumber(lo)) / step) + 1
        elseif part:match("^%d+$") then
          count = count + 1
        else
          return nil
        end
      end
      return count, tonumber(throttle)
    end""")
helper("state_name", """
    -- Base job state as text. Values are the job_states enum in slurm.h; the
    -- bits above 0xff are flags such as JOB_REQUEUE.
    local STATE_NAMES = { [0] = "PENDING", [1] = "RUNNING", [2] = "SUSPENDED", [3] = "COMPLETED",
                          [4] = "CANCELLED", [5] = "FAILED", [6] = "TIMEOUT", [7] = "NODE_FAIL",
                          [8] = "PREEMPTED", [9] = "BOOT_FAIL", [10] = "DEADLINE", [11] = "OUT_OF_MEMORY" }
    local function state_name(job_state)
      return STATE_NAMES[(job_state or 0) % 256] or "UNKNOWN"
    end""")
helper("elapsed_of", """
    -- Run time in seconds, 0 for jobs that never started.
    local function elapsed_of(job_rec)
      local start, finish = job_rec.start_time or 0, job_rec.end_time or 0
      if start <= 0 or finish < start then return 0 end
      return finish - start
    end""")
helper("jstr", """
    -- Minimal JSON string encoder for log lines.
    local function jstr(value)
      if value == nil then return "null" end
      local s = tostring(value):gsub('[%c"\\\\]', function(c)
        if c == '"' then return '\\\\"' elseif c == "\\\\" then return "\\\\\\\\" else return " " end
      end)
      return '"' .. s .. '"'
    end""")
helper("append_line", """
    -- Append one line to a local file. Returns false when the file cannot be opened.
    local function append_line(path, line)
      local fh = io.open(path, "a")
      if fh == nil then return false end
      fh:write(line, "\\n")
      fh:close()
      return true
    end""")
helper("gpus_allocated", """
    -- GPUs in a formatted TRES string such as "cpu=8,mem=64G,node=1,gres/gpu=2".
    local function gpus_allocated(tres)
      return tonumber((tres or ""):match("gres/gpu=(%d+)")) or 0
    end""")
# -- helpers for cli_filter
helper("client_reject", """
    -- cli_filter runs in the user's own process: log_error prints to their terminal.
    local function client_reject(fmt, ...)
      slurm.log_error("%s", string.format(fmt, ...))
      return slurm.ERROR
    end""")
helper("client_note", """
    local function client_note(fmt, ...)
      slurm.log_info("%s", string.format(fmt, ...))
    end""")
# -- helpers for standalone programs
helper("sh", """
    -- Run a command and return its output with the trailing newline removed.
    local function sh(cmd)
      local fh = io.popen(cmd .. " 2>/dev/null")
      if fh == nil then return "" end
      local out = fh:read("*a") or ""
      fh:close()
      return (out:gsub("%s+$", ""))
    end""")
helper("run", """
    -- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
    local function run(cmd)
      local a, _, c = os.execute(cmd)
      if a == true or a == 0 then return true end
      if type(a) == "number" then return false end
      return c == 0
    end""")
helper("log", """
    -- Send a line to syslog so it shows up next to slurmd messages.
    local function log(fmt, ...)
      local msg = string.format(fmt, ...)
      os.execute("logger -t " .. TAG .. " -- '" .. msg:gsub("'", "") .. "'")
    end""")
helper("env", """
    local function env(name, default)
      local v = os.getenv(name)
      if v == nil or v == "" then return default end
      return v
    end""")
helper("read_file", """
    -- Whole file as a string, or nil when it cannot be read.
    local function read_file(path)
      local fh = io.open(path, "r")
      if fh == nil then return nil end
      local data = fh:read("*a")
      fh:close()
      return data
    end""")
helper("drain", """
    -- Drain this node with a reason an operator can act on.
    local function drain(reason)
      local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
      os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                               node, reason:gsub("'", "")))
    end""")
helper("safe_id", """
    -- Accept only plain job ids and user names before putting them in a path or command.
    local function safe_id(value)
      return value ~= nil and value:match("^[%w_%.%-]+$") ~= nil and not value:find("..", 1, true)
    end""")

HDEPS = {"gpu_count": [], "drain": ["sh"]}

PROGRAMS = {
    "Prolog": ("Prolog", "runs as root on each compute node before the job's first step"),
    "Epilog": ("Epilog", "runs as root on each compute node after the job ends"),
    "PrologSlurmctld": ("PrologSlurmctld", "runs as SlurmUser on the controller before the job starts"),
    "EpilogSlurmctld": ("EpilogSlurmctld", "runs as SlurmUser on the controller after the job ends"),
    "TaskProlog": ("TaskProlog", "runs as the job user before every task; stdout lines of the form export NAME=value change the task environment"),
    "TaskEpilog": ("TaskEpilog", "runs as the job user after every task"),
    "HealthCheckProgram": ("HealthCheckProgram", "runs as root on every node at HealthCheckInterval"),
    "RebootProgram": ("RebootProgram", "runs as root on a node when scontrol reboot is issued"),
    "ResumeProgram": ("ResumeProgram", "runs as SlurmUser on the controller with a hostlist of nodes to power up"),
    "SuspendProgram": ("SuspendProgram", "runs as SlurmUser on the controller with a hostlist of nodes to power down"),
    "UnkillableStepProgram": ("UnkillableStepProgram", "runs as root on a node when a step cannot be killed within UnkillableStepTimeout"),
    "MailProg": ("MailProg", "is called by slurmctld as SlurmUser in place of /bin/mail: -s subject recipient"),
    "strigger": ("strigger program", "is registered with strigger and runs as the trigger owner on the controller"),
    "SrunProlog": ("SrunProlog", "runs as the user on the submit host just before srun launches a step"),
    "SrunEpilog": ("SrunEpilog", "runs as the user on the submit host after an srun step ends"),
    "cron": ("admin utility", "is run by an administrator or from cron on a host with Slurm client commands"),
    "NodeFeaturesHelper": ("node_features/helpers script", "is called by the node_features/helpers plugin to report or set active node features"),
    "JobContainerInit": ("job_container/tmpfs InitScript", "runs as root on the node inside the job's new mount namespace before the job starts"),
}


def _used_helpers(text):
    used, changed = set(), True
    while changed:
        changed = False
        for n in HORDER:
            if n in used:
                continue
            scope = text + "\n".join(H[u] for u in used)
            if re.search(r"(?<![\w.:])" + n + r"\s*\(", scope):
                used.add(n)
                changed = True
    return [n for n in HORDER if n in used]


def _cfg_lines(cfg):
    out = []
    for line in textwrap.dedent(cfg).strip("\n").split("\n"):
        if not line.strip():
            continue
        if re.match(r"^[A-Z][A-Z0-9_]*\s*=", line):
            out.append("local " + line)
        else:
            out.append(line)
    return out


def cfg_table(cfg):
    rows = []
    for line in textwrap.dedent(cfg).strip("\n").split("\n"):
        m = re.match(r"^([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*(?:--\s*(.*))?$", line)
        if m:
            val = m.group(2)
            if val.rstrip().endswith("{") and "}" not in val:
                val = "table, see script"
            rows.append(dict(name=m.group(1), default=val, meaning=m.group(3) or ""))
    return rows


def _indent(code, n=2):
    code = textwrap.dedent(code).strip("\n")
    return "\n".join((" " * n + l) if l.strip() else "" for l in code.split("\n"))


def _tail(code):
    """Append the default success return unless the body already ends in a return."""
    last = [l for l in code.split("\n") if re.match(r"^  \S", l)][-1]
    if re.match(r"^  return\b", last):
        return code
    return code + "\n  return slurm.SUCCESS"


def _header(e, plugin_line, install_line):
    wrapped = textwrap.fill(e["summary"], 76, initial_indent="  ", subsequent_indent="  ", break_on_hyphens=False)
    return ("--[[\n  %s.lua\n  %s\n\n%s\n\n  %s\n  %s\n\n"
            "  Field and option names checked against Slurm %s source.\n"
            "  Documentation and test cases: %s%s/\n"
            "  Wirewalk Advisory. Provided as is, without warranty. Try it on a test\n"
            "  controller before production.\n]]\n") % (
        e["slug"], e["title"], wrapped, plugin_line, install_line, SLURM_VER, BASE_URL, e["slug"])


BB_SIG = {
    "slurm_bb_job_process": "job_script, uid, gid, job_info",
    "slurm_bb_pools": "",
    "slurm_bb_job_teardown": "job_id, job_script, hurry, uid, gid",
    "slurm_bb_setup": "job_id, uid, gid, pool, bb_size, job_script, job_info",
    "slurm_bb_data_in": "job_id, job_script, uid, gid, job_info",
    "slurm_bb_test_data_in": "job_id, job_script, uid, gid, job_info",
    "slurm_bb_real_size": "job_id, uid, gid, job_info",
    "slurm_bb_paths": "job_id, job_script, path_file, uid, gid, job_info",
    "slurm_bb_pre_run": "job_id, job_script, uid, gid, job_info",
    "slurm_bb_post_run": "job_id, job_script, uid, gid, job_info",
    "slurm_bb_data_out": "job_id, job_script, uid, gid, job_info",
    "slurm_bb_test_data_out": "job_id, job_script, uid, gid, job_info",
    "slurm_bb_get_status": "uid, gid, ...",
}
BB_DEFAULT = {
    "slurm_bb_pools": 'return slurm.SUCCESS, \'{"pools":[{"id":"scratch","quantity":1000,"granularity":1}]}\'',
    "slurm_bb_get_status": 'return slurm.SUCCESS, "ok\\n"',
    "slurm_bb_test_data_in": "return slurm.SUCCESS, \"done\"" if False else "return slurm.SUCCESS",
}


def build(e):
    k = e["kind"]
    parts = []
    body_text = " ".join(str(e.get(x, "")) for x in ("body", "pre", "pre_submit", "defaults", "post", "cfg", "mod"))
    if k == "burst_buffer":
        body_text += " ".join(e["funcs"].values())
    helpers = _used_helpers(body_text)
    cfg = _cfg_lines(e["cfg"]) if e["cfg"].strip() else []
    if k == "program" and "log" in helpers and not any(l.startswith("local TAG") for l in cfg):
        cfg.insert(0, 'local TAG = "%s"  -- syslog tag' % e["slug"])

    def common():
        if cfg:
            parts.append("-- Settings. Edit these for your site.\n" + "\n".join(cfg))
        if helpers:
            parts.append("\n\n".join(H[h] for h in helpers))
        if e["pre"].strip():
            parts.append(textwrap.dedent(e["pre"]).strip("\n"))

    if k == "job_submit":
        parts.append(_header(e, "Slurm job_submit/lua plugin script.",
                             "Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua."))
        common()
        if e.get("raw"):
            parts.append(textwrap.dedent(e["body"]).strip("\n"))
            parts.append("return slurm.SUCCESS")
            src = "\n\n".join(parts) + "\n"
            return src
        parts.append("local function check(job_desc, part_list, uid, job_rec)\n%s\nend" % _tail(_indent(e["body"])))
        parts.append("function slurm_job_submit(job_desc, part_list, submit_uid)\n  return check(job_desc, part_list, submit_uid, nil)\nend")
        if e["mod"] == "same":
            m = "  return check(job_desc, part_list, modify_uid, job_rec)"
        elif e["mod"]:
            m = _tail(_indent(e["mod"]))
        else:
            m = "  return slurm.SUCCESS"
        parts.append("function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)\n%s\nend" % m)
        parts.append("return slurm.SUCCESS")
    elif k == "cli_filter":
        parts.append(_header(e, "Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).",
                             "Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua."))
        common()
        for fn, sig, key in (("slurm_cli_setup_defaults", "options, early_pass", "defaults"),
                             ("slurm_cli_pre_submit", "options, pack_offset", "pre_submit"),
                             ("slurm_cli_post_submit", "offset, job_id, step_id", "post")):
            b = _tail(_indent(e[key])) if e[key].strip() else "  return slurm.SUCCESS"
            parts.append("function %s(%s)\n%s\nend" % (fn, sig, b))
        parts.append("return slurm.SUCCESS")
    elif k == "jobcomp":
        parts.append(_header(e, "Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).",
                             "Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua."))
        common()
        parts.append("function slurm_jobcomp_log_record(job_rec, event)\n%s\nend" % _tail(_indent(e["body"])))
        parts.append("return slurm.SUCCESS")
    elif k == "burst_buffer":
        parts.append(_header(e, "Slurm burst_buffer/lua plugin script.",
                             "Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua."))
        common()
        for fn, sig in BB_SIG.items():
            b = e["funcs"].get(fn)
            if b is None:
                b = BB_DEFAULT.get(fn, "return slurm.SUCCESS")
                if fn == "slurm_bb_job_process":
                    b = "return slurm.SUCCESS"
            parts.append("function %s(%s)\n%s\nend" % (fn, sig, _indent(b)))
        parts.append("return slurm.SUCCESS")
    elif k == "program":
        name, when = PROGRAMS[e["sub"]]
        hdr = _header(e, "Standalone Lua program for Slurm %s." % name,
                      "It %s." % when)
        parts.append("#!/usr/bin/env lua\n" + hdr)
        common()
        parts.append(textwrap.dedent(e["body"]).strip("\n"))
    src = "\n\n".join(parts) + "\n"
    assert "endraw" not in src, "endraw in " + e["slug"]
    return src


# ---------------------------------------------------------------- testing
def lua_lit(o):
    if o is None:
        return "nil"
    if o is True:
        return "true"
    if o is False:
        return "false"
    if isinstance(o, (int, float)):
        return repr(float(o)) if isinstance(o, float) else str(o)
    if isinstance(o, str):
        if o.startswith("@"):
            return o[1:]
        return '"' + "".join(chr(b) if (32 <= b < 127 and b not in (34, 92)) else "\\%03d" % b
                             for b in o.encode()) + '"'
    if isinstance(o, (list, tuple)):
        return "{" + ", ".join(lua_lit(x) for x in o) + "}"
    if isinstance(o, dict):
        return "{" + ", ".join("[%s]=%s" % (lua_lit(k), lua_lit(v)) for k, v in o.items()) + "}"
    raise TypeError(o)


def _consts():
    c = dict(SUCCESS=0, ERROR=-1, FAILURE=-1, NO_VAL=4294967294, NO_VAL16=65534, NO_VAL8=254,
             NO_VAL64="@18446744073709551614.0", INFINITE=4294967295, INFINITE16=65535,
             INFINITE64="@18446744073709551615.0", NICE_OFFSET=2147483648,
             MAIL_JOB_BEGIN=1, MAIL_JOB_END=2, MAIL_JOB_FAIL=4, MAIL_JOB_REQUEUE=8, MAIL_JOB_TIME100=16,
             MAIL_JOB_TIME890=32, MAIL_JOB_TIME80=64, MAIL_JOB_TIME50=128, MAIL_JOB_STAGE_OUT=256,
             MAIL_INVALID_DEPEND=1024, MEM_PER_CPU="@9223372036854775808.0",
             JOB_SHARED_NONE=0, JOB_SHARED_OK=1, JOB_SHARED_USER=2, JOB_SHARED_MCS=3,
             ALLOC_SID_ADMIN_HOLD=1, ALLOC_SID_USER_HOLD=2, KILL_INV_DEP=1, NO_KILL_INV_DEP=2,
             GRES_ENFORCE_BIND=16, SPREAD_JOB=256, USE_MIN_NODES=512, GRES_DISABLE_BIND=524288,
             CLUSTER_NAME="cluster")
    bit = 2 ** 20
    for n in API["consts"]:
        if n not in c:
            c[n] = bit
            bit *= 2
    code = 2000
    for n in API["errs"]:
        if n.startswith("ESLURM") or n.startswith("ESPANK") or n.startswith("ESLURMD"):
            c[n] = code
            code += 1
    return c


CONSTS = _consts()
DEF = {}
GETK = {}
for _n, _v in API["get"].items():
    GETK[_n] = _v["kind"]
    d = _v["default"]
    if _v["kind"] == "num":
        DEF[_n] = {"NO_VAL": "@slurm.NO_VAL", "NO_VAL16": "@slurm.NO_VAL16", "NO_VAL64": "@slurm.NO_VAL64"}.get(d, 0.0)
for _n in ("min_mem_per_cpu", "min_mem_per_node"):
    GETK[_n] = "num"
    DEF.pop(_n, None)
for _n in ("shared", "oversubscribe"):
    GETK[_n] = "num"
    DEF[_n] = "@slurm.NO_VAL16"
for _n in ("core_spec", "thread_spec"):
    GETK[_n] = "num"
    DEF[_n] = "@slurm.NO_VAL16"
for _n in ("pack_job_offset", "het_job_offset"):
    GETK[_n] = "num"
    DEF[_n] = "@slurm.NO_VAL"
GETK["cron_job"] = "bool"
GETK["environment"] = "other"
GETK["argv"] = "other"
DEF.update(mail_type=0.0, user_id=1000.0, group_id=1000.0, argc=0.0, immediate=0.0, bitflags=0.0)
for _n in API["set"] + list(API["get"]):
    GETK.setdefault(_n, "str")
STR_DEF = dict(user_name="alice", alloc_node="login01", default_account="proj123", work_dir="/home/alice/run")

DEFAULT_PARTS = {
    "batch": dict(name="batch", flag_default=1, max_time=2880, default_time=60, max_nodes=64, min_nodes=1,
                  state_up=1, total_nodes=64, total_cpus=4096, max_mem_per_node=256000, priority_tier=1,
                  priority_job_factor=1, max_cpus_per_node=64),
    "debug": dict(name="debug", flag_default=0, max_time=30, default_time=10, max_nodes=2, min_nodes=1,
                  state_up=1, total_nodes=4, total_cpus=256, priority_tier=2, priority_job_factor=1),
    "gpu": dict(name="gpu", flag_default=0, max_time=1440, default_time=60, max_nodes=8, min_nodes=1,
                state_up=1, total_nodes=16, total_cpus=1024, priority_tier=1, priority_job_factor=1,
                allow_accounts="proj123,ai-lab", qos="gpu"),
    "long": dict(name="long", flag_default=0, max_time=20160, default_time=1440, max_nodes=16, min_nodes=1,
                 state_up=1, total_nodes=16, total_cpus=1024, priority_tier=1, priority_job_factor=1),
    "bigmem": dict(name="bigmem", flag_default=0, max_time=2880, default_time=60, max_nodes=2, min_nodes=1,
                   state_up=1, total_nodes=4, total_cpus=256, max_mem_per_node=2000000, priority_tier=1,
                   priority_job_factor=1),
}

SMOKE_J = [
    {},
    dict(script="#!/bin/bash\n#SBATCH -t 10\nsrun ./a.out\n", time_limit=60, partition="batch", account="proj123",
         qos="normal", name="run1", num_tasks=4, cpus_per_task=2, min_nodes=1, max_nodes=1, min_cpus=8,
         min_mem_per_cpu=2000, std_out="/home/alice/run/slurm-%j.out", mail_user="alice@example.org",
         mail_type=2, environment={"HOME": "/home/alice", "PATH": "/usr/bin", "USER": "alice"},
         features="avx512", comment="test", argv=["run.sh"], argc=1, work_dir="/home/alice/run"),
    dict(partition="gpu", tres_per_node="gres/gpu:a100:2", time_limit=600, num_tasks=1, cpus_per_task=8,
         min_mem_per_node=64000, account="ai-lab", script="#!/bin/bash\npython train.py\n"),
    dict(partition="debug,batch", time_limit=30, tres_per_job="gres/gpu:1", name="interactive"),
    dict(script="#!/bin/sh\n./task $SLURM_ARRAY_TASK_ID\n", array_inx="0-999%50", time_limit=5, min_nodes=2,
         max_nodes=4, ntasks_per_node=16, req_nodes="node[001-004]", exc_nodes="node009",
         dependency="afterok:1234", reservation="maint", licenses="matlab:2", nice=2147483648 + 100,
         begin_time=1800000000, wckey="w", shared=0, requeue=1, priority=0, user_id=0, user_name="root"),
]

LUA_MODS = {}


def _runtimes():
    import lupa.lua54, lupa.lua51
    return {"5.4": lupa.lua54.LuaRuntime, "5.1": lupa.lua51.LuaRuntime}


MOCK_SRC = open(os.path.join(HERE, "mock.lua")).read()

DRIVER = r"""
local mock_src, script_src, A, T, name = ...
local loader = loadstring or load
local M = assert(loader(mock_src, "=mock"))()
M.install(A)
M.jobcomp = (T.kind == "jobcomp")
local chunk, err = loader(script_src, "=" .. name)
if not chunk then return "syntax: " .. tostring(err) end
local function fail(s) return s end
local function run_chunk()
  local ok, e = pcall(chunk)
  if not ok then
    if type(e) == "table" and e.exit then return e.exit end
    error(e, 0)
  end
  return 0
end
local function num(v) return type(v) == "number" end
local function same(a, b)
  if num(a) and num(b) then return math.abs(a - b) < 1e-6 end
  return a == b
end
local res
if T.kind == "program" then
  local ok, code = pcall(run_chunk)
  if not ok then return "runtime: " .. tostring(code) end
  if T.exit ~= nil and code ~= T.exit then
    return "exit " .. tostring(code) .. ", expected " .. tostring(T.exit) .. " ran=" .. table.concat(M.ran, " | ")
  end
else
  local ok, e = pcall(chunk)
  if not ok then return "load: " .. tostring(e) end
  if T.kind == "job_submit" then
    local vals = {}
    for k, v in pairs(T.d) do
      if type(v) == "number" then v = v + 0.0 end
      vals[k] = v
    end
    if vals.argv then local a = {}; for i, v in ipairs(vals.argv) do a[i - 1] = v end; vals.argv = a end
    local function copy(t) local c = {}; for k, v in pairs(t) do c[k] = v end; return c end
    local jd = M.job_desc(copy(vals), A)
    local parts = {}
    for n, p in pairs(A.parts) do parts[n] = M.strict(p, A.part_fields, "partition") end
    local ok2, rc
    if T.rec then
      ok2, rc = pcall(slurm_job_modify, jd, M.strict(T.rec, A.jobrec_fields, "job_rec"), parts, T.uid)
    else
      for _ = 2, (T.calls or 1) do
        if T.tick then A.now = A.now + T.tick end
        pcall(slurm_job_submit, M.job_desc(copy(vals), A), parts, T.uid)
      end
      if T.calls and T.tick then A.now = A.now + T.tick end
      if T.calls then jd = M.job_desc(copy(vals), A) end
      ok2, rc = pcall(slurm_job_submit, jd, parts, T.uid)
    end
    if not ok2 then return "runtime: " .. tostring(rc) end
    if type(rc) ~= "number" then return "returned " .. type(rc) .. " instead of a number" end
    if T.rc ~= nil and rc ~= T.rc then
      return "rc " .. tostring(rc) .. ", expected " .. tostring(T.rc) .. " user=" .. table.concat(M.log.user, " | ")
    end
  elseif T.kind == "cli_filter" then
    local o = M.options(T.d, A.cli_names)
    local ok2, rc
    if T.phase == "defaults" then ok2, rc = pcall(slurm_cli_setup_defaults, o, T.early or false)
    elseif T.phase == "post" then
      if T.prefirst then pcall(slurm_cli_pre_submit, o, 0) end
      ok2, rc = pcall(slurm_cli_post_submit, 0, T.job_id or 1234, T.step_id or slurm.NO_VAL)
    else ok2, rc = pcall(slurm_cli_pre_submit, o, T.offset or 0) end
    if not ok2 then return "runtime: " .. tostring(rc) end
    if type(rc) ~= "number" then return "returned " .. type(rc) .. " instead of a number" end
    if T.rc ~= nil and rc ~= T.rc then
      return "rc " .. tostring(rc) .. ", expected " .. tostring(T.rc) .. " err=" .. table.concat(M.log.error, " | ")
    end
  elseif T.kind == "jobcomp" then
    local vals = {}
    for k, v in pairs(T.d) do if type(v) == "number" then v = v + 0.0 end vals[k] = v end
    M.store = vals
    for _ = 2, (T.calls or 1) do
      pcall(slurm_jobcomp_log_record, M.strict(vals, A.jobrec_fields, "job_rec"), T.event or "job finish")
    end
    local ok2, rc = pcall(slurm_jobcomp_log_record, M.strict(vals, A.jobrec_fields, "job_rec"), T.event or "job finish")
    if not ok2 then return "runtime: " .. tostring(rc) end
    if rc ~= slurm.SUCCESS and not T.anyrc then return "rc " .. tostring(rc) end
  elseif T.kind == "burst_buffer" then
    for fn in pairs(A.bb_funcs) do
      if type(_G[fn]) ~= "function" then return "missing " .. fn end
    end
    local args = T.args or {}
    for i, a in ipairs(args) do
      if type(a) == "table" then args[i] = M.strict(a, A.jobinfo_fields, "job_info") end
    end
    local unpack = table.unpack or unpack
    local r = { pcall(_G[T.fn], unpack(args, 1, T.nargs or #args)) }
    if not r[1] then return "runtime: " .. tostring(r[2]) end
    if type(r[2]) ~= "number" then return T.fn .. " returned " .. type(r[2]) end
    if T.rc ~= nil and r[2] ~= T.rc then return "rc " .. tostring(r[2]) .. ", expected " .. tostring(T.rc) .. " msg=" .. tostring(r[3]) end
    if T.ret and not tostring(r[3]):find(T.ret, 1, true) then return "second return '" .. tostring(r[3]) .. "' lacks '" .. T.ret .. "'" end
  end
end
-- shared expectations
if T.out then
  for k, v in pairs(T.out) do
    local got = M.store[k]
    if v == "@unset" then
      if got ~= nil then return "expected " .. k .. " unset, got " .. tostring(got) end
    elseif k == "environment" then
      for ek, ev in pairs(v) do
        if M.envstore == nil or M.envstore[ek] ~= ev then
          return "env " .. ek .. " = " .. tostring(M.envstore and M.envstore[ek]) .. ", expected " .. tostring(ev) end
      end
    elseif not same(got, v) then
      return "field " .. k .. " = " .. tostring(got) .. ", expected " .. tostring(v)
    end
  end
end
local function has(list, sub) for _, x in ipairs(list) do if x:find(sub, 1, true) then return true end end return false end
for _, sub in ipairs(T.ran or {}) do if not has(M.ran, sub) then return "did not run '" .. sub .. "'; ran: " .. table.concat(M.ran, " | ") end end
for _, sub in ipairs(T.nran or {}) do if has(M.ran, sub) then return "unexpectedly ran '" .. sub .. "'" end end
if T.msg and not has(M.log.user, T.msg) and not has(M.log.error, T.msg) and not has(M.log.info, T.msg) then
  return "no message containing '" .. T.msg .. "'; user=" .. table.concat(M.log.user, " | ") .. " err=" .. table.concat(M.log.error, " | ") .. " info=" .. table.concat(M.log.info, " | ") end
if T.stdout and not table.concat(M.stdout):find(T.stdout, 1, true) then return "stdout lacks '" .. T.stdout .. "': " .. table.concat(M.stdout) end
if T.nstdout and table.concat(M.stdout):find(T.nstdout, 1, true) then return "stdout has '" .. T.nstdout .. "'" end
if T.stderr and not table.concat(M.stderr):find(T.stderr, 1, true) then return "stderr lacks '" .. T.stderr .. "': " .. table.concat(M.stderr) end
for p, sub in pairs(T.wrote or {}) do
  if not (M.wrote[p] or ""):find(sub, 1, true) then return "file " .. p .. " lacks '" .. sub .. "': " .. tostring(M.wrote[p]) end
end
for _, p in ipairs(T.nwrote or {}) do
  if M.wrote[p] ~= nil and M.wrote[p] ~= "" then return "file " .. p .. " was written: " .. M.wrote[p] end
end
-- float noise such as "60.0" in a message means a number was concatenated raw
for _, bucket in pairs(M.log) do for _, line in ipairs(bucket) do
  if line:find("%d%.0[^%d]") or line:find("%d%.0$") or line:find("e%+%d%d") then return "message shows a raw float: " .. line end
end end
return "ok"
"""


def rc_val(rc):
    if rc is None:
        return None
    if rc == "OK":
        return 0
    if rc == "ERROR":
        return -1
    assert rc in CONSTS, "unknown return code " + rc
    return CONSTS[rc]


def norm_test(e, t):
    """Return a dict understood by DRIVER."""
    k = e["kind"]
    if k in ("job_submit", "cli_filter"):
        if isinstance(t, dict):
            t = dict(t)
            d, rc, out = t.pop("d", {}), t.pop("rc", "OK"), t.pop("out", None)
            o = t
        else:
            d, rc = t[0], t[1]
            out = t[2] if len(t) > 2 else None
            o = dict(t[3]) if len(t) > 3 else {}
        T = dict(kind=k, d=dict(d), rc=rc, out=out, **o)
    else:
        T = dict(t)
        T["kind"] = k
        T.setdefault("d", {})
    return T


def env_for(T, k):
    A = dict(consts=CONSTS, now=T.get("now", 1798819200),  # 2027-01-01 16:00 UTC, a Friday
             env=T.get("env", {}), files=T.get("files", {}), popen=T.get("popen", {}), exec=T.get("exec", {}),
             arg=T.get("arg", []), qos_prio=T.get("qos_prio", {}), resvs=T.get("resvs", {}), jobs=T.get("jobs", {}),
             resv_fields={n: True for n in API["resv"]},
             jobrec_fields={n: True for n in API["fn_slurm_lua_job_record_field"]},
             jobinfo_fields={n: True for n in API["fn__lua_job_info_field"]},
             part_fields={n: True for n in API["part"]},
             bb_funcs={n: True for n in BB_SIG})
    if k == "job_submit":
        A["get"] = GETK
        A["set"] = {n: True for n in API["set"]}
        A["def"] = dict(DEF, **{n: v for n, v in STR_DEF.items()})
        parts = T.get("parts")
        A["parts"] = parts if parts is not None else DEFAULT_PARTS
    if k == "cli_filter":
        A["cli_names"] = {n: True for n in API["cli_opts"] + ["type", "spank", "spank_job_env"]}
    return A


def run_one(rt_cls, src, e, T):
    rt = rt_cls(unpack_returned_tuples=True)
    k = e["kind"]
    A = env_for(T, k)
    t = {x: y for x, y in T.items() if x not in ("files", "popen", "exec", "env", "parts", "qos_prio", "resvs", "jobs", "why")}
    if "rc" in t:
        t["rc"] = rc_val(t["rc"])
    t.setdefault("uid", 1000)
    if src.startswith("#!"):
        src = "--" + src[2:]  # the lua interpreter skips a shebang line; load() does not
    code = "slurm = %s\nreturn (function(...) %s end)(%s, %s, %s, %s, %s)" % (
        lua_lit(CONSTS), DRIVER, lua_lit(MOCK_SRC), lua_lit(src), lua_lit(A), lua_lit(t), lua_lit(e["slug"]))
    try:
        return rt.execute(code)
    except Exception as ex:  # noqa
        return "harness: %s" % ex


def test_all(only=None, verbose=False):
    rts = _runtimes()
    fails, ncase = [], 0
    for e in REG:
        if only and e["slug"] not in only:
            continue
        src = e.get("src") or build(e)
        e["src"] = src
        cases = [norm_test(e, t) for t in e["tests"]]
        if not cases:
            fails.append((e["slug"], "-", "no tests"))
        extra = []
        if e["kind"] == "job_submit":
            for s in SMOKE_J:
                extra.append(dict(kind="job_submit", d=dict(s), rc=None))
            extra.append(dict(kind="job_submit", d=dict(time_limit=120, partition="long"), rc=None,
                              rec=dict(job_id=77, user_id=1000, partition="batch", time_limit=60, account="proj123",
                                       qos="normal", name="run1", job_state=0, priority=1000)))
        elif e["kind"] == "cli_filter":
            for s in ({"type": "sbatch"}, {"type": "srun", "time": "10", "partition": "debug", "pty": "set"},
                      {"type": "salloc", "gres": "gpu:2", "mem": "4G", "ntasks": "4", "job-name": "x"}):
                for ph in ("pre", "defaults", "post"):
                    extra.append(dict(kind="cli_filter", d=dict(s), rc=None, phase=ph))
        for ver, cls in rts.items():
            for i, T in enumerate(cases + extra):
                ncase += 1
                r = run_one(cls, src, e, T)
                if r != "ok":
                    fails.append((e["slug"], "lua%s #%d%s" % (ver, i, "" if i < len(cases) else " (smoke)"), r))
    return fails, ncase


def load_specs():
    g = dict(J=J, C=C, JC=JC, BB=BB, P=P, cat=cat, src_of=src_of)
    for f in sorted(glob.glob(os.path.join(HERE, "specs", "*.py"))):
        exec(compile(open(f).read(), f, "exec"), dict(g))


if __name__ == "__main__":
    load_specs()
    only = set(sys.argv[1:]) or None
    fails, n = test_all(only)
    from collections import Counter
    print("scripts:", len(REG), dict(Counter(e["kind"] for e in REG)))
    print("cases run (both Lua versions):", n, "failures:", len(fails))
    seen = set()
    for f in fails:
        if f[0] in seen:
            continue
        seen.add(f[0])
        print("FAIL", f[0], f[1], f[2][:300])
    sys.exit(1 if fails else 0)
