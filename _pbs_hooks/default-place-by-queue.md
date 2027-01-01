---
layout: script
title: "Set a default PBS place spec per queue"
seo_title: "Set a default PBS place spec per queue"
description: "PBS queuejob hook that applies a per-queue default placement such as scatter:excl or pack when the job has no -l place, so MPI and serial queues behave."
summary: "The server-wide default placement suits either packed serial work or scattered MPI work, not both. This hook lets each queue have its own default while leaving explicit requests alone."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS queuejob hook"
code_language: python
filename: "default-place-by-queue.py"
download: /assets/pbs-hooks/default-place-by-queue.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs default place", "pbs scatter excl default", "pbs place per queue", "pbs mpi job placement"]
related:
  - { slug: block-exclusive-placement, title: "Block place=excl on shared PBS queues" }
  - { slug: require-whole-node-core-counts, title: "Require whole-node core counts in a PBS queue" }
  - { slug: default-walltime-by-queue, title: "Set a default PBS walltime per queue" }
  - { slug: default-project-from-group, title: "Set the PBS project from the user's Unix group" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
---
{% raw %}
## What it does

- Accepts unchanged any job that sets place.
- Looks up the submission queue in PLACE_BY_QUEUE.
- Sets Resource_List.place when the queue has an entry.

## The script

[Download default-place-by-queue.py](/assets/pbs-hooks/default-place-by-queue.py){: .download-link} 52 lines, Python 3.

```python
# default-place-by-queue.py - Set a default PBS place spec per queue
#
# The server-wide default placement suits either packed serial work or
# scattered MPI work, not both. This hook lets each queue have its own default
# while leaving explicit requests alone.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Default place value per queue.
PLACE_BY_QUEUE = {'mpi': 'scatter:excl',
 'serial': 'pack:shared',
 'wholenode': 'scatter:exclhost'}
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
    if _rl(job, "place") is not None:
        e.accept()
    value = PLACE_BY_QUEUE.get(_qname(job))
    if value:
        job.Resource_List["place"] = pbs.place(value)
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
| `PLACE_BY_QUEUE` | `{'mpi': 'scatter:excl', 'serial': 'pack:shared', 'wholenode…` | Default place value per queue. |

## Install

```
qmgr -c "create hook default_place_by_queue"
qmgr -c "set hook default_place_by_queue event = queuejob"
qmgr -c "import hook default_place_by_queue application/x-python default default-place-by-queue.py"
qmgr -c "set hook default_place_by_queue enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- resources_default.place on a queue achieves the same for jobs that arrive there; the hook also covers jobs later moved by routing.

{% endraw %}
