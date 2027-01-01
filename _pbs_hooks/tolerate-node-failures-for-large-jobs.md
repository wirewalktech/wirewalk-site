---
layout: script
title: "Let large PBS jobs tolerate node failures at start"
seo_title: "Let large PBS jobs tolerate node failures at start"
description: "PBS queuejob hook that sets tolerate_node_failures=job_start on jobs above a chunk count, so one bad node at startup does not requeue the whole job."
summary: "The more nodes a job spans, the more likely one of them fails its prologue or join and sends the whole job back to the queue. Marking big jobs as failure-tolerant at start lets PBS continue with healthy nodes when paired with a node-release hook."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS queuejob hook"
code_language: python
filename: "tolerate-node-failures-for-large-jobs.py"
download: /assets/pbs-hooks/tolerate-node-failures-for-large-jobs.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs tolerate_node_failures", "pbs reliable job startup", "pbs large job requeue node failure", "pbs release_nodes hook"]
related:
  - { slug: rerun-job-on-node-failure, title: "Requeue PBS jobs that exit with infrastructure error codes" }
  - { slug: check-filesystems-before-job, title: "Check required filesystems before a PBS job starts" }
  - { slug: cap-total-cores-per-job, title: "Cap the total cores a single PBS job can request" }
  - { slug: set-sandbox-private-by-queue, title: "Run PBS jobs in a private sandbox per queue" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large PBS jobs only outside business hours" }
---
{% raw %}
## What it does

- Counts the chunks in the select statement.
- For jobs at or above MIN_CHUNKS that do not set the attribute, sets tolerate_node_failures to job_start.
- Leaves smaller jobs and explicit user choices alone.

## The script

[Download tolerate-node-failures-for-large-jobs.py](/assets/pbs-hooks/tolerate-node-failures-for-large-jobs.py){: .download-link} 62 lines, Python 3.

```python
# tolerate-node-failures-for-large-jobs.py - Let large PBS jobs tolerate node failures at start
#
# The more nodes a job spans, the more likely one of them fails its prologue
# or join and sends the whole job back to the queue. Marking big jobs as
# failure-tolerant at start lets PBS continue with healthy nodes when paired
# with a node-release hook.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Chunk count at which the attribute is set.
MIN_CHUNKS = 64
# Value to set: job_start or all.
VALUE = 'job_start'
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


def main(e):
    job = e.job
    if job.tolerate_node_failures:
        e.accept()
    if sum(n for n, _ in _chunks(job)) >= MIN_CHUNKS:
        job.tolerate_node_failures = VALUE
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
| `MIN_CHUNKS` | `64` | Chunk count at which the attribute is set. |
| `VALUE` | `job_start` | Value to set: job_start or all. |

## Install

```
qmgr -c "create hook tolerate_node_failures_for_large_jobs"
qmgr -c "set hook tolerate_node_failures_for_large_jobs event = queuejob"
qmgr -c "import hook tolerate_node_failures_for_large_jobs application/x-python default tolerate-node-failures-for-large-jobs.py"
qmgr -c "set hook tolerate_node_failures_for_large_jobs enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The attribute only helps if the job requested spare chunks or a launch hook calls release_nodes to drop failed nodes; on its own it changes little.
- Needs a PBS version with reliable job startup (18.x or later).

{% endraw %}
