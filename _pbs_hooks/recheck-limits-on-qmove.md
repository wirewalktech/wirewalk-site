---
layout: script
title: "Re-check walltime and size limits on PBS qmove"
seo_title: "Re-check walltime and size limits on PBS qmove"
description: "PBS movejob hook that applies the destination queue's walltime and core limits when a job is moved, since queuejob hooks never see qmove."
summary: "Limits enforced in a queuejob hook are checked once, at submission. A job moved later with qmove arrives in its new queue unchecked, so this hook repeats the size and time checks for the destination."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "PBS movejob hook"
code_language: python
filename: "recheck-limits-on-qmove.py"
download: /assets/pbs-hooks/recheck-limits-on-qmove.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qmove bypass limits", "pbs movejob hook limits", "pbs queue limits after move", "pbs resources_max qmove"]
related:
  - { slug: restrict-qmove-destinations, title: "Control which PBS queues users can qmove jobs into" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
  - { slug: cap-total-cores-per-job, title: "Cap the total cores a single PBS job can request" }
  - { slug: route-interactive-jobs, title: "Route interactive PBS jobs to the interactive queue" }
  - { slug: require-walltime, title: "Require a walltime on every PBS job" }
---
{% raw %}
## What it does

- Reads the job's walltime and total cores from its existing resource list.
- Looks up the destination queue's limits in the LIMITS table.
- Rejects the move when the job exceeds either limit.

## The script

[Download recheck-limits-on-qmove.py](/assets/pbs-hooks/recheck-limits-on-qmove.py){: .download-link} 88 lines, Python 3.

```python
# recheck-limits-on-qmove.py - Re-check walltime and size limits on PBS qmove
#
# Limits enforced in a queuejob hook are checked once, at submission. A job
# moved later with qmove arrives in its new queue unchecked, so this hook
# repeats the size and time checks for the destination.
#
# Hook event: movejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Per-queue limits applied to moved jobs. Queues not listed are not checked.
LIMITS = {'debug': {'walltime': '00:30:00', 'cores': 64},
 'short': {'walltime': '02:00:00', 'cores': 1024}}
# Users exempt from the checks.
OPERATORS = ['root']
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


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    job = e.job
    dest = str(job.queue) if job.queue else ""
    lim = LIMITS.get(dest)
    if not lim:
        e.accept()
    wt = _rl(job, "walltime")
    if "walltime" in lim and wt is not None and \
            int(wt) > int(pbs.duration(lim["walltime"])):
        e.reject("Job walltime %s exceeds the %s limit of queue '%s'."
                 % (wt, lim["walltime"], dest))
    cores = _total(job, "ncpus", 1)
    if "cores" in lim and cores > lim["cores"]:
        e.reject("Job uses %d cores; queue '%s' allows %d."
                 % (cores, dest, lim["cores"]))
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
| `LIMITS` | `{'debug': {'walltime': '00:30:00', 'cores': 64}, 'short': {…` | Per-queue limits applied to moved jobs. Queues not listed are not checked. |
| `OPERATORS` | `['root']` | Users exempt from the checks. |

## Install

```
qmgr -c "create hook recheck_limits_on_qmove"
qmgr -c "set hook recheck_limits_on_qmove event = movejob"
qmgr -c "import hook recheck_limits_on_qmove application/x-python default recheck-limits-on-qmove.py"
qmgr -c "set hook recheck_limits_on_qmove enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Keep the LIMITS table in step with the tables in your queuejob hooks, or generate both from one file.

{% endraw %}
