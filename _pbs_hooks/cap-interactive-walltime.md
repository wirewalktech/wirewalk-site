---
layout: script
title: "Cap and default the walltime of interactive PBS jobs"
seo_title: "Cap and default the walltime of interactive PBS jobs"
description: "PBS queuejob hook that gives qsub -I sessions a default walltime and rejects interactive requests longer than a limit, with a lower one for GPUs."
summary: "Interactive sessions are often left open and idle, holding cores or GPUs for days. This hook bounds how long an interactive session can ask for and fills in a short default."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: arrays-interactive
category_title: "Job arrays and interactive jobs"
kind_label: "PBS queuejob hook"
code_language: python
filename: "cap-interactive-walltime.py"
download: /assets/pbs-hooks/cap-interactive-walltime.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs interactive job walltime limit", "pbs qsub -I time limit", "pbs idle interactive sessions", "pbs interactive gpu limit"]
related:
  - { slug: route-interactive-jobs, title: "Route interactive PBS jobs to the interactive queue" }
  - { slug: limit-interactive-sessions-per-user, title: "Limit concurrent interactive PBS sessions per user" }
  - { slug: kill-idle-interactive-jobs, title: "End idle interactive PBS jobs" }
  - { slug: cap-array-size, title: "Cap the size of PBS job arrays" }
  - { slug: require-walltime, title: "Require a walltime on every PBS job" }
---
{% raw %}
## What it does

- Ignores batch jobs.
- Sets DEFAULT_WALLTIME on interactive jobs that give none.
- Rejects interactive jobs above MAX_WALLTIME, or above MAX_GPU_WALLTIME when GPUs are requested.

## The script

[Download cap-interactive-walltime.py](/assets/pbs-hooks/cap-interactive-walltime.py){: .download-link} 81 lines, Python 3.

```python
# cap-interactive-walltime.py - Cap and default the walltime of interactive PBS jobs
#
# Interactive sessions are often left open and idle, holding cores or GPUs for
# days. This hook bounds how long an interactive session can ask for and fills
# in a short default.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Walltime for interactive jobs that request none.
DEFAULT_WALLTIME = '01:00:00'
# Longest interactive session.
MAX_WALLTIME = '08:00:00'
# Longest interactive session that holds GPUs.
MAX_GPU_WALLTIME = '04:00:00'
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _chunks(job):
    """Return [(count, {resource: value}), ...] parsed from the select spec."""
    sel = _rl(job, "select")
    out = []
    if sel is None:
        return out
    for part in str(sel).split("+"):
        fields = part.split(":")
        count = 1
        if fields and fields[0].isdigit():
            count = int(fields.pop(0))
        out.append((count, dict(f.split("=", 1) for f in fields if "=" in f)))
    return out


def _total(job, name, per_chunk_default=0):
    """Job-wide total of an integer resource: from select when present,
    otherwise from the job-wide Resource_List value."""
    chunks = _chunks(job)
    if chunks:
        return sum(n * int(r.get(name, per_chunk_default)) for n, r in chunks)
    val = _rl(job, name)
    return int(val) if val is not None else 0


def main(e):
    job = e.job
    if not job.interactive:
        e.accept()
    wt = _rl(job, "walltime")
    if wt is None:
        job.Resource_List["walltime"] = pbs.duration(DEFAULT_WALLTIME)
        e.accept()
    gpu = _total(job, "ngpus") > 0
    limit = pbs.duration(MAX_GPU_WALLTIME if gpu else MAX_WALLTIME)
    if int(wt) > int(limit):
        e.reject("Interactive %ssessions are limited to %s; submit longer work "
                 "as a batch job." % ("GPU " if gpu else "", limit))
    e.accept()


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `DEFAULT_WALLTIME` | `01:00:00` | Walltime for interactive jobs that request none. |
| `MAX_WALLTIME` | `08:00:00` | Longest interactive session. |
| `MAX_GPU_WALLTIME` | `04:00:00` | Longest interactive session that holds GPUs. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource ngpus type=long,flag=nh"
qmgr -c "create hook cap_interactive_walltime"
qmgr -c "set hook cap_interactive_walltime event = queuejob"
qmgr -c "import hook cap_interactive_walltime application/x-python default cap-interactive-walltime.py"
qmgr -c "set hook cap_interactive_walltime enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
