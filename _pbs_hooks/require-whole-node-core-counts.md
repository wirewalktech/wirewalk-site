---
layout: script
title: "Require whole-node core counts in a PBS queue"
seo_title: "Require whole-node core counts in a PBS queue"
description: "PBS queuejob hook for whole-node queues: rejects select chunks whose ncpus is not the full core count of a node, so accounting matches real usage."
summary: "In a queue that hands out whole nodes, a chunk of 3 cores still occupies all of them but is charged for 3. This hook makes every chunk ask for the full node so the request and the charge agree."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "require-whole-node-core-counts.py"
download: /assets/pbs-hooks/require-whole-node-core-counts.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs whole node queue", "pbs ncpus must match node", "pbs exclusive node accounting", "pbs full node request"]
related:
  - { slug: block-exclusive-placement, title: "Block place=excl on shared PBS queues" }
  - { slug: default-place-by-queue, title: "Set a default PBS place spec per queue" }
  - { slug: route-by-core-count, title: "Route PBS jobs by total core count" }
  - { slug: restrict-submit-hosts, title: "Allow PBS job submission only from login nodes" }
  - { slug: drop-page-cache-after-job, title: "Drop the page cache after whole-node PBS jobs" }
---
{% raw %}
## What it does

- Applies only to queues listed in WHOLE_NODE_QUEUES.
- Checks that each select chunk asks for one of the core counts in NODE_CORE_COUNTS.
- Rejects other values and shows the accepted counts.

## The script

[Download require-whole-node-core-counts.py](/assets/pbs-hooks/require-whole-node-core-counts.py){: .download-link} 73 lines, Python 3.

```python
# require-whole-node-core-counts.py - Require whole-node core counts in a PBS queue
#
# In a queue that hands out whole nodes, a chunk of 3 cores still occupies all
# of them but is charged for 3. This hook makes every chunk ask for the full
# node so the request and the charge agree.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues that allocate whole nodes.
WHOLE_NODE_QUEUES = ['wholenode']
# Core counts of the node types in those queues.
NODE_CORE_COUNTS = [64, 128]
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
    if _qname(job) not in WHOLE_NODE_QUEUES:
        e.accept()
    chunks = _chunks(job)
    if not chunks:
        e.reject("queue '%s' needs a select request of whole nodes, for example "
                 "-l select=2:ncpus=%d" % (_qname(job), NODE_CORE_COUNTS[0]))
    for _, res in chunks:
        if int(res.get("ncpus", 1)) not in NODE_CORE_COUNTS:
            e.reject("queue '%s' allocates whole nodes: ncpus per chunk must be "
                     "one of %s, got %s." % (_qname(job), NODE_CORE_COUNTS,
                                             res.get("ncpus", 1)))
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
| `WHOLE_NODE_QUEUES` | `['wholenode']` | Queues that allocate whole nodes. |
| `NODE_CORE_COUNTS` | `[64, 128]` | Core counts of the node types in those queues. |

## Install

```
qmgr -c "create hook require_whole_node_core_counts"
qmgr -c "set hook require_whole_node_core_counts event = queuejob"
qmgr -c "import hook require_whole_node_core_counts application/x-python default require-whole-node-core-counts.py"
qmgr -c "set hook require_whole_node_core_counts enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
