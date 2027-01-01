---
layout: script
title: "Cap the size of PBS job arrays"
seo_title: "Cap the size of PBS job arrays"
description: "PBS queuejob hook that parses the qsub -J range and rejects job arrays with more subjobs than a per-queue limit, with the count in the message."
summary: "The server-wide max_array_size applies to every queue alike and reports a bare error. This hook gives per-queue limits and tells the user how many subjobs they asked for."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: arrays-interactive
category_title: "Job arrays and interactive jobs"
kind_label: "PBS queuejob hook"
code_language: python
filename: "cap-array-size.py"
download: /assets/pbs-hooks/cap-array-size.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs max_array_size per queue", "pbs job array limit", "pbs qsub -J too large", "pbs array subjobs limit hook"]
related:
  - { slug: default-array-run-limit, title: "Give large PBS job arrays a default concurrency limit" }
  - { slug: block-arrays-in-queues, title: "Block job arrays in selected PBS queues" }
  - { slug: throttle-submission-rate, title: "Throttle PBS job submissions per user per minute" }
  - { slug: cap-interactive-walltime, title: "Cap and default the walltime of interactive PBS jobs" }
  - { slug: cap-exported-environment-size, title: "Cap the size of the environment passed to PBS jobs" }
---
{% raw %}
## What it does

- Reads array_indices_submitted and parses start, end and step.
- Computes the number of subjobs.
- Rejects arrays above the limit for the submission queue.

## The script

[Download cap-array-size.py](/assets/pbs-hooks/cap-array-size.py){: .download-link} 54 lines, Python 3.

```python
# cap-array-size.py - Cap the size of PBS job arrays
#
# The server-wide max_array_size applies to every queue alike and reports a
# bare error. This hook gives per-queue limits and tells the user how many
# subjobs they asked for.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Largest array per queue.
MAX_SUBJOBS = {'debug': 10, 'gpu': 500}
# Limit for queues not listed.
DEFAULT_MAX_SUBJOBS = 5000
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    spec = job.array_indices_submitted
    if not spec:
        e.accept()
    m = re.match(r"^(\d+)-(\d+)(?::(\d+))?", str(spec))
    if not m:
        e.accept()  # single index or a form PBS itself will validate
    start, end, step = int(m.group(1)), int(m.group(2)), int(m.group(3) or 1)
    count = (end - start) // max(step, 1) + 1
    queue = _qname(job)
    limit = MAX_SUBJOBS.get(queue, DEFAULT_MAX_SUBJOBS)
    if count > limit:
        e.reject("array has %d subjobs; queue '%s' allows %d. Split the array "
                 "or pack several tasks into each subjob."
                 % (count, queue or "default", limit))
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
| `MAX_SUBJOBS` | `{'debug': 10, 'gpu': 500}` | Largest array per queue. |
| `DEFAULT_MAX_SUBJOBS` | `5000` | Limit for queues not listed. |

## Install

```
qmgr -c "create hook cap_array_size"
qmgr -c "set hook cap_array_size event = queuejob"
qmgr -c "import hook cap_array_size application/x-python default cap-array-size.py"
qmgr -c "set hook cap_array_size enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
