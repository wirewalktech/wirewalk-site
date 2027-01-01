---
layout: script
title: "Turn long PBS jobs into shrink-to-fit jobs"
seo_title: "Turn long PBS jobs into shrink-to-fit jobs"
description: "PBS queuejob hook that converts a plain walltime into a min_walltime and max_walltime pair in chosen queues, so jobs can start early in backfill gaps."
summary: "Checkpointing jobs can use whatever time is free before a reservation or maintenance window, but only if they are submitted as shrink-to-fit. This hook converts jobs in opt-in queues automatically."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS queuejob hook"
code_language: python
filename: "enable-shrink-to-fit.py"
download: /assets/pbs-hooks/enable-shrink-to-fit.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs shrink to fit", "pbs min_walltime max_walltime", "pbs backfill before maintenance", "pbs stf jobs"]
related:
  - { slug: default-walltime-by-queue, title: "Set a default PBS walltime per queue" }
  - { slug: hold-jobs-crossing-maintenance, title: "Keep PBS jobs from running into a maintenance window" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
  - { slug: tolerate-node-failures-for-large-jobs, title: "Let large PBS jobs tolerate node failures at start" }
  - { slug: route-by-walltime, title: "Route PBS jobs to short, medium or long queues" }
---
{% raw %}
## What it does

- Applies to queues in STF_QUEUES when the job sets walltime but neither min_walltime nor max_walltime.
- Sets max_walltime to the requested walltime and min_walltime to a fraction of it, with a floor.
- Leaves every other job unchanged.

## The script

[Download enable-shrink-to-fit.py](/assets/pbs-hooks/enable-shrink-to-fit.py){: .download-link} 59 lines, Python 3.

```python
# enable-shrink-to-fit.py - Turn long PBS jobs into shrink-to-fit jobs
#
# Checkpointing jobs can use whatever time is free before a reservation or
# maintenance window, but only if they are submitted as shrink-to-fit. This
# hook converts jobs in opt-in queues automatically.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues whose jobs tolerate a shorter run (they checkpoint and restart).
STF_QUEUES = ['flex']
# min_walltime as a fraction of the requested walltime.
MIN_FRACTION = 0.25
# Never set min_walltime below this.
MIN_FLOOR_SECONDS = 1800
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    wt = _rl(job, "walltime")
    if _qname(job) not in STF_QUEUES or wt is None:
        e.accept()
    if _rl(job, "min_walltime") is not None or _rl(job, "max_walltime") is not None:
        e.accept()
    low = max(int(int(wt) * MIN_FRACTION), MIN_FLOOR_SECONDS)
    if low >= int(wt):
        e.accept()  # too short to be worth shrinking
    job.Resource_List["max_walltime"] = pbs.duration(int(wt))
    job.Resource_List["min_walltime"] = pbs.duration(low)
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
| `STF_QUEUES` | `['flex']` | Queues whose jobs tolerate a shorter run (they checkpoint and restart). |
| `MIN_FRACTION` | `0.25` | min_walltime as a fraction of the requested walltime. |
| `MIN_FLOOR_SECONDS` | `1800` | Never set min_walltime below this. |

## Install

```
qmgr -c "create hook enable_shrink_to_fit"
qmgr -c "set hook enable_shrink_to_fit event = queuejob"
qmgr -c "import hook enable_shrink_to_fit application/x-python default enable-shrink-to-fit.py"
qmgr -c "set hook enable_shrink_to_fit enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The scheduler sets the real walltime when it starts a shrink-to-fit job; the application must read the time it was given and checkpoint before it ends.
- Confirm on your version how the server treats a job that carries walltime together with min_walltime.

{% endraw %}
