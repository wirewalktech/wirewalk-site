---
layout: script
title: "Reject very short PBS jobs outside the debug queue"
seo_title: "Reject very short PBS jobs outside the debug queue"
description: "PBS queuejob hook that rejects jobs with a walltime under a minimum outside listed queues, to stop floods of tiny jobs that thrash the scheduler."
summary: "Thousands of one-minute jobs cost more in scheduling and node setup than they do in compute. This hook pushes that work into job arrays or a task farm by refusing tiny walltimes outside queues meant for them."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "reject-short-walltime-jobs.py"
download: /assets/pbs-hooks/reject-short-walltime-jobs.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs minimum walltime", "pbs reject short jobs", "too many small jobs pbs", "pbs scheduler overload short jobs"]
related:
  - { slug: require-walltime, title: "Require a walltime on every PBS job" }
  - { slug: throttle-submission-rate, title: "Throttle PBS job submissions per user per minute" }
  - { slug: cap-array-size, title: "Cap the size of PBS job arrays" }
  - { slug: require-memory-request, title: "Require a memory request on every PBS job" }
  - { slug: default-walltime-by-queue, title: "Set a default PBS walltime per queue" }
---
{% raw %}
## What it does

- Skips queues listed in SHORT_OK_QUEUES and jobs with no walltime.
- Rejects when the requested walltime is below MIN_WALLTIME_SECONDS.
- The message tells the user to batch the work or use the debug queue.

## The script

[Download reject-short-walltime-jobs.py](/assets/pbs-hooks/reject-short-walltime-jobs.py){: .download-link} 54 lines, Python 3.

```python
# reject-short-walltime-jobs.py - Reject very short PBS jobs outside the debug queue
#
# Thousands of one-minute jobs cost more in scheduling and node setup than
# they do in compute. This hook pushes that work into job arrays or a task
# farm by refusing tiny walltimes outside queues meant for them.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Smallest walltime accepted outside the exempt queues.
MIN_WALLTIME_SECONDS = 300
# Queues where short jobs are fine.
SHORT_OK_QUEUES = ['debug', 'interactive']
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
    if wt is None or _qname(job) in SHORT_OK_QUEUES:
        e.accept()
    if int(wt) < MIN_WALLTIME_SECONDS:
        e.reject("walltime %s is shorter than the %d second minimum. Group short "
                 "tasks into one job or a job array, or use queue %s."
                 % (wt, MIN_WALLTIME_SECONDS, SHORT_OK_QUEUES[0]))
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
| `MIN_WALLTIME_SECONDS` | `300` | Smallest walltime accepted outside the exempt queues. |
| `SHORT_OK_QUEUES` | `['debug', 'interactive']` | Queues where short jobs are fine. |

## Install

```
qmgr -c "create hook reject_short_walltime_jobs"
qmgr -c "set hook reject_short_walltime_jobs event = queuejob"
qmgr -c "import hook reject_short_walltime_jobs application/x-python default reject-short-walltime-jobs.py"
qmgr -c "set hook reject_short_walltime_jobs enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- A user can pad the walltime to get past the check; pair it with accounting reports on actual run time.

{% endraw %}
