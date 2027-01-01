---
layout: script
title: "Block place=excl on shared PBS queues"
seo_title: "Block place=excl on shared PBS queues"
description: "PBS queuejob hook that rejects place=excl and place=exclhost requests outside listed queues, so small jobs cannot take whole nodes for themselves."
summary: "A two-core job with place=excl holds an entire node and the accounting only shows two cores. This hook keeps exclusive placement for the queues where whole-node use is intended."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "block-exclusive-placement.py"
download: /assets/pbs-hooks/block-exclusive-placement.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs place excl restrict", "pbs exclusive node small job", "pbs exclhost policy", "pbs place hook"]
related:
  - { slug: default-place-by-queue, title: "Set a default PBS place spec per queue" }
  - { slug: require-whole-node-core-counts, title: "Require whole-node core counts in a PBS queue" }
  - { slug: cap-total-cores-per-job, title: "Cap the total cores a single PBS job can request" }
  - { slug: restrict-submit-hosts, title: "Allow PBS job submission only from login nodes" }
  - { slug: route-by-walltime, title: "Route PBS jobs to short, medium or long queues" }
---
{% raw %}
## What it does

- Reads Resource_List.place and splits it into its colon-separated parts.
- Accepts if neither excl nor exclhost is present, or the queue allows exclusive placement.
- Rejects otherwise, or rewrites the request to shared if REWRITE is True.

## The script

[Download block-exclusive-placement.py](/assets/pbs-hooks/block-exclusive-placement.py){: .download-link} 58 lines, Python 3.

```python
# block-exclusive-placement.py - Block place=excl on shared PBS queues
#
# A two-core job with place=excl holds an entire node and the accounting only
# shows two cores. This hook keeps exclusive placement for the queues where
# whole-node use is intended.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues where exclusive placement is allowed.
EXCL_QUEUES = ['wholenode', 'bigmem']
# Instead of rejecting, replace excl/exclhost with shared and accept.
REWRITE = False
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
    place = _rl(job, "place")
    if place is None or _qname(job) in EXCL_QUEUES:
        e.accept()
    parts = str(place).split(":")
    if "excl" not in parts and "exclhost" not in parts:
        e.accept()
    if REWRITE:
        parts = ["shared" if p in ("excl", "exclhost") else p for p in parts]
        job.Resource_List["place"] = pbs.place(":".join(parts))
        e.accept()
    e.reject("place=%s is only allowed in queue(s): %s"
             % (place, ", ".join(EXCL_QUEUES)))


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
| `EXCL_QUEUES` | `['wholenode', 'bigmem']` | Queues where exclusive placement is allowed. |
| `REWRITE` | `False` | Instead of rejecting, replace excl/exclhost with shared and accept. |

## Install

```
qmgr -c "create hook block_exclusive_placement"
qmgr -c "set hook block_exclusive_placement event = queuejob"
qmgr -c "import hook block_exclusive_placement application/x-python default block-exclusive-placement.py"
qmgr -c "set hook block_exclusive_placement enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
