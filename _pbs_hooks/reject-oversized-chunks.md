---
layout: script
title: "Reject PBS chunks larger than any node"
seo_title: "Reject PBS chunks larger than any node"
description: "PBS queuejob hook that compares each select chunk with the largest node shape on the cluster and rejects chunks that can never be placed."
summary: "A chunk with more ncpus or GPUs than any single node offers stays queued forever with a comment most users never read. Rejecting it at qsub gives an immediate, specific error."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "reject-oversized-chunks.py"
download: /assets/pbs-hooks/reject-oversized-chunks.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job can never run", "pbs chunk larger than node", "pbs insufficient resources ncpus", "pbs select validation"]
related:
  - { slug: cap-memory-per-cpu, title: "Cap memory per CPU in PBS job requests" }
  - { slug: cap-total-cores-per-job, title: "Cap the total cores a single PBS job can request" }
  - { slug: require-select-syntax, title: "Reject old nodes= and ncpus= PBS requests" }
  - { slug: block-exclusive-placement, title: "Block place=excl on shared PBS queues" }
  - { slug: tolerate-node-failures-for-large-jobs, title: "Let large PBS jobs tolerate node failures at start" }
---
{% raw %}
## What it does

- Parses every chunk of the select statement.
- Compares each listed resource against the per-node maximum in NODE_MAX.
- Rejects on the first chunk that does not fit, naming the resource and the maximum.

## The script

[Download reject-oversized-chunks.py](/assets/pbs-hooks/reject-oversized-chunks.py){: .download-link} 69 lines, Python 3.

```python
# reject-oversized-chunks.py - Reject PBS chunks larger than any node
#
# A chunk with more ncpus or GPUs than any single node offers stays queued
# forever with a comment most users never read. Rejecting it at qsub gives an
# immediate, specific error.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Largest value of each integer resource available on one node.
NODE_MAX = {'ncpus': 128, 'ngpus': 8}
# Upper bound on the total number of chunks (the number of vnodes is a
# sensible value).
MAX_CHUNKS = 4096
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
    chunks = _chunks(job)
    if sum(n for n, _ in chunks) > MAX_CHUNKS:
        e.reject("select asks for %d chunks; the cluster has at most %d."
                 % (sum(n for n, _ in chunks), MAX_CHUNKS))
    for _, res in chunks:
        for name, most in NODE_MAX.items():
            if name in res and int(res[name]) > most:
                e.reject("a chunk asks for %s=%s but no node has more than %d. "
                         "Split the request into more chunks."
                         % (name, res[name], most))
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
| `NODE_MAX` | `{'ncpus': 128, 'ngpus': 8}` | Largest value of each integer resource available on one node. |
| `MAX_CHUNKS` | `4096` | Upper bound on the total number of chunks (the number of vnodes is a sensible value). |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource ngpus type=long,flag=nh"
qmgr -c "create hook reject_oversized_chunks"
qmgr -c "set hook reject_oversized_chunks event = queuejob"
qmgr -c "import hook reject_oversized_chunks application/x-python default reject-oversized-chunks.py"
qmgr -c "set hook reject_oversized_chunks enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- NODE_MAX is static. Update it when node types are added, or generate it from pbsnodes output.

{% endraw %}
