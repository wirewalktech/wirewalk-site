---
layout: script
title: "Give large PBS job arrays a default concurrency limit"
seo_title: "Give large PBS job arrays a default concurrency limit"
description: "PBS queuejob hook that sets max_run_subjobs on job arrays submitted without a %limit, so one array cannot occupy every free core at once."
summary: "An array of thousands of subjobs with no concurrency limit starts on every free slot the moment it is eligible. This hook applies a default cap that users can still lower or, within a ceiling, raise."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: arrays-interactive
category_title: "Job arrays and interactive jobs"
kind_label: "PBS queuejob hook"
code_language: python
filename: "default-array-run-limit.py"
download: /assets/pbs-hooks/default-array-run-limit.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs array concurrency limit", "pbs max_run_subjobs", "pbs qsub -J percent limit", "pbs array takes all nodes"]
related:
  - { slug: cap-array-size, title: "Cap the size of PBS job arrays" }
  - { slug: block-arrays-in-queues, title: "Block job arrays in selected PBS queues" }
  - { slug: limit-queued-core-hours-per-user, title: "Limit the core-hours one user can have queued in PBS" }
  - { slug: cap-interactive-walltime, title: "Cap and default the walltime of interactive PBS jobs" }
  - { slug: strip-subjob-mail-for-arrays, title: "Stop per-subjob mail from large PBS job arrays" }
---
{% raw %}
## What it does

- Ignores jobs that are not arrays.
- If the array has no max_run_subjobs, sets it to DEFAULT_RUN_LIMIT.
- If the user asked for more than MAX_RUN_LIMIT, lowers it to that ceiling.

## The script

[Download default-array-run-limit.py](/assets/pbs-hooks/default-array-run-limit.py){: .download-link} 41 lines, Python 3.

```python
# default-array-run-limit.py - Give large PBS job arrays a default concurrency limit
#
# An array of thousands of subjobs with no concurrency limit starts on every
# free slot the moment it is eligible. This hook applies a default cap that
# users can still lower or, within a ceiling, raise.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Concurrent subjobs when the user gives no %limit.
DEFAULT_RUN_LIMIT = 100
# Highest %limit a user may ask for.
MAX_RUN_LIMIT = 500
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    if not job.array_indices_submitted:
        e.accept()
    current = job.max_run_subjobs
    if current is None or str(current) == "":
        job.max_run_subjobs = DEFAULT_RUN_LIMIT
    elif int(current) > MAX_RUN_LIMIT:
        job.max_run_subjobs = MAX_RUN_LIMIT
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
| `DEFAULT_RUN_LIMIT` | `100` | Concurrent subjobs when the user gives no %limit. |
| `MAX_RUN_LIMIT` | `500` | Highest %limit a user may ask for. |

## Install

```
qmgr -c "create hook default_array_run_limit"
qmgr -c "set hook default_array_run_limit event = queuejob"
qmgr -c "import hook default_array_run_limit application/x-python default default-array-run-limit.py"
qmgr -c "set hook default_array_run_limit enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- max_run_subjobs (qsub -J 1-100%5) exists in current OpenPBS and recent PBS Professional; older versions do not have it and the hook will fail there.

{% endraw %}
