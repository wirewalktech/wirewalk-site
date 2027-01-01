---
layout: script
title: "Set a default PBS walltime per queue"
seo_title: "Set a default PBS walltime per queue"
description: "PBS queuejob hook that fills in a per-queue default walltime when the user gave none, and tells the scheduler a realistic run time for backfill."
summary: "Without a walltime the scheduler assumes the queue maximum, which blocks backfill around the job. This hook assigns a short, per-queue default and logs that it did so."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS queuejob hook"
code_language: python
filename: "default-walltime-by-queue.py"
download: /assets/pbs-hooks/default-walltime-by-queue.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs default walltime", "pbs resources_default walltime hook", "pbs backfill no walltime", "pbs set walltime automatically"]
related:
  - { slug: require-walltime, title: "Require a walltime on every PBS job" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
  - { slug: default-mem-per-cpu, title: "Fill in PBS memory from cores when none is requested" }
  - { slug: default-place-by-queue, title: "Set a default PBS place spec per queue" }
  - { slug: reject-short-walltime-jobs, title: "Reject very short PBS jobs outside the debug queue" }
---
{% raw %}
## What it does

- Accepts unchanged any job that already has a walltime.
- Looks up the default for the submission queue, or the fallback value.
- Sets Resource_List.walltime and writes a line to the server log.

## The script

[Download default-walltime-by-queue.py](/assets/pbs-hooks/default-walltime-by-queue.py){: .download-link} 53 lines, Python 3.

```python
# default-walltime-by-queue.py - Set a default PBS walltime per queue
#
# Without a walltime the scheduler assumes the queue maximum, which blocks
# backfill around the job. This hook assigns a short, per-queue default and
# logs that it did so.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Default walltime per queue.
DEFAULTS = {'debug': '00:15:00', 'workq': '01:00:00', 'long': '24:00:00'}
# Default for queues not listed and for jobs submitted without -q.
FALLBACK = '01:00:00'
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
    if _rl(job, "walltime") is not None:
        e.accept()
    value = DEFAULTS.get(_qname(job), FALLBACK)
    job.Resource_List["walltime"] = pbs.duration(value)
    pbs.logmsg(pbs.LOG_DEBUG, "%s: set walltime=%s for %s"
               % (e.hook_name, value, e.requestor))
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
| `DEFAULTS` | `{'debug': '00:15:00', 'workq': '01:00:00', 'long': '24:00:0…` | Default walltime per queue. |
| `FALLBACK` | `01:00:00` | Default for queues not listed and for jobs submitted without -q. |

## Install

```
qmgr -c "create hook default_walltime_by_queue"
qmgr -c "set hook default_walltime_by_queue event = queuejob"
qmgr -c "import hook default_walltime_by_queue application/x-python default default-walltime-by-queue.py"
qmgr -c "set hook default_walltime_by_queue enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- resources_default.walltime on the queue does the same without a hook; use the hook when you want the value logged or computed.

{% endraw %}
