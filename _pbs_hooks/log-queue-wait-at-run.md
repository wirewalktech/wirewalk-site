---
layout: script
title: "Log how long each PBS job waited before it ran"
seo_title: "Log how long each PBS job waited before it ran"
description: "PBS runjob hook that computes each job's queue wait from its queue time when the scheduler starts it and writes the figure as a JSON line per start."
summary: "Wait time is the number users care about most and the one the scheduler does not report directly. This hook records it at the moment of each start, by queue and job size, so you can chart it."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: audit-notify
category_title: "Accounting, audit and notifications"
kind_label: "PBS runjob hook"
code_language: python
filename: "log-queue-wait-at-run.py"
download: /assets/pbs-hooks/log-queue-wait-at-run.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs queue wait time", "pbs job wait statistics", "pbs runjob hook logging", "pbs time in queue report"]
related:
  - { slug: write-job-end-record, title: "Write a JSON record when each PBS job ends" }
  - { slug: log-submissions-as-json, title: "Log every PBS job submission as a JSON line" }
  - { slug: report-stuck-queued-jobs, title: "Report PBS jobs that have been queued for too long" }
  - { slug: report-long-down-nodes, title: "Send a daily digest of PBS nodes that stay down" }
  - { slug: enable-shrink-to-fit, title: "Turn long PBS jobs into shrink-to-fit jobs" }
---
{% raw %}
## What it does

- Reads the job's qtime and the current time.
- Appends a JSON line with job ID, owner, queue, cores, walltime and wait in seconds.
- Always accepts the run request.

## The script

[Download log-queue-wait-at-run.py](/assets/pbs-hooks/log-queue-wait-at-run.py){: .download-link} 61 lines, Python 3.

```python
# log-queue-wait-at-run.py - Log how long each PBS job waited before it ran
#
# Wait time is the number users care about most and the one the scheduler does
# not report directly. This hook records it at the moment of each start, by
# queue and job size, so you can chart it.
#
# Hook event: runjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import json
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# File to append to, on the server host.
LOG_FILE = '/var/spool/pbs/site/queue_wait.jsonl'
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _append(path, record):
    """Append one JSON line; never let logging break the event."""
    try:
        with open(path, "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot write %s: %s" % (path, exc))


def main(e):
    job = e.job
    now = int(time.time())
    qtime = int(job.qtime) if job.qtime else now
    wt = _rl(job, "walltime")
    _append(LOG_FILE, {
        "ts": now, "job": str(job.id),
        "owner": str(job.Job_Owner or "").split("@")[0],
        "queue": str(job.queue) if job.queue else "",
        "ncpus": int(_rl(job, "ncpus") or 0),
        "walltime_s": int(wt) if wt is not None else None,
        "wait_s": max(now - qtime, 0), "run_count": int(job.run_count or 0)})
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
| `LOG_FILE` | `/var/spool/pbs/site/queue_wait.jsonl` | File to append to, on the server host. |

## Install

```
qmgr -c "create hook log_queue_wait_at_run"
qmgr -c "set hook log_queue_wait_at_run event = runjob"
qmgr -c "set hook log_queue_wait_at_run order = 900"
qmgr -c "import hook log_queue_wait_at_run application/x-python default log-queue-wait-at-run.py"
qmgr -c "set hook log_queue_wait_at_run enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 2 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- A runjob hook runs for every start attempt, including ones that fail later; a requeued job appears more than once, with run_count telling the attempts apart.
- A server with any runjob hook sends every run request through the hook machinery, which adds a little latency per job start.

{% endraw %}
