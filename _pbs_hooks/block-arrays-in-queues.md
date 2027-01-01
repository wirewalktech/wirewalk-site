---
layout: script
title: "Block job arrays in selected PBS queues"
seo_title: "Block job arrays in selected PBS queues"
description: "PBS queuejob hook that rejects job arrays in queues meant for single sessions, such as interactive, debug or visualization queues."
summary: "Debug and interactive queues promise a fast start for one small job per person. A job array there takes every slot and removes that promise for everyone else."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: arrays-interactive
category_title: "Job arrays and interactive jobs"
kind_label: "PBS queuejob hook"
code_language: python
filename: "block-arrays-in-queues.py"
download: /assets/pbs-hooks/block-arrays-in-queues.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs no arrays in debug queue", "pbs block job arrays", "pbs max_array_size queue", "pbs array policy"]
related:
  - { slug: cap-array-size, title: "Cap the size of PBS job arrays" }
  - { slug: default-array-run-limit, title: "Give large PBS job arrays a default concurrency limit" }
  - { slug: route-interactive-jobs, title: "Route interactive PBS jobs to the interactive queue" }
  - { slug: cap-interactive-walltime, title: "Cap and default the walltime of interactive PBS jobs" }
  - { slug: block-exclusive-placement, title: "Block place=excl on shared PBS queues" }
---
{% raw %}
## What it does

- Checks whether the job is an array.
- Rejects arrays submitted to a queue in NO_ARRAY_QUEUES.
- Accepts everything else.

## The script

[Download block-arrays-in-queues.py](/assets/pbs-hooks/block-arrays-in-queues.py){: .download-link} 40 lines, Python 3.

```python
# block-arrays-in-queues.py - Block job arrays in selected PBS queues
#
# Debug and interactive queues promise a fast start for one small job per
# person. A job array there takes every slot and removes that promise for
# everyone else.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues that do not accept job arrays.
NO_ARRAY_QUEUES = ['debug', 'interactive', 'viz']
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    queue = _qname(job)
    if job.array_indices_submitted and queue in NO_ARRAY_QUEUES:
        e.reject("Job arrays are not accepted in queue '%s'." % queue)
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
| `NO_ARRAY_QUEUES` | `['debug', 'interactive', 'viz']` | Queues that do not accept job arrays. |

## Install

```
qmgr -c "create hook block_arrays_in_queues"
qmgr -c "set hook block_arrays_in_queues event = queuejob"
qmgr -c "import hook block_arrays_in_queues application/x-python default block-arrays-in-queues.py"
qmgr -c "set hook block_arrays_in_queues enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Setting max_array_size=1 on the queue also blocks arrays; the hook only adds a clearer message.

{% endraw %}
