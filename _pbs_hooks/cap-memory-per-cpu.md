---
layout: script
title: "Cap memory per CPU in PBS job requests"
seo_title: "Cap memory per CPU in PBS job requests"
description: "PBS queuejob hook that rejects chunks asking for more memory per core than the nodes have, so jobs do not strand cores or sit unrunnable forever."
summary: "A chunk that asks for 1 core and most of a node's memory blocks the other cores on that node, and one that asks for more memory than any node has never runs. This hook catches both at submission."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "cap-memory-per-cpu.py"
download: /assets/pbs-hooks/cap-memory-per-cpu.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs memory per core limit", "pbs mem ncpus ratio", "pbs job never runs too much memory", "pbs stranded cores"]
related:
  - { slug: require-memory-request, title: "Require a memory request on every PBS job" }
  - { slug: route-large-memory-jobs, title: "Route high-memory PBS jobs to the himem queue" }
  - { slug: reject-oversized-chunks, title: "Reject PBS chunks larger than any node" }
  - { slug: cap-total-cores-per-job, title: "Cap the total cores a single PBS job can request" }
  - { slug: default-mem-per-cpu, title: "Fill in PBS memory from cores when none is requested" }
---
{% raw %}
## What it does

- Parses each chunk of the select statement for ncpus and mem.
- Rejects a chunk whose mem exceeds MAX_CHUNK_MEM_GB, since it cannot fit on any node.
- Rejects a chunk whose mem per ncpus exceeds MAX_GB_PER_CPU unless the queue is exempt.

## The script

[Download cap-memory-per-cpu.py](/assets/pbs-hooks/cap-memory-per-cpu.py){: .download-link} 78 lines, Python 3.

```python
# cap-memory-per-cpu.py - Cap memory per CPU in PBS job requests
#
# A chunk that asks for 1 core and most of a node's memory blocks the other
# cores on that node, and one that asks for more memory than any node has
# never runs. This hook catches both at submission.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Highest memory per core allowed outside the exempt queues, in GB.
MAX_GB_PER_CPU = 8.0
# Memory of the largest node: no single chunk may ask for more.
MAX_CHUNK_MEM_GB = 1024
# Queues where the per-core ratio is not enforced.
HIMEM_QUEUES = ['himem']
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
    queue = _qname(job)
    for count, res in _chunks(job):
        if "mem" not in res:
            continue
        gb = pbs.size_to_kbytes(pbs.size(res["mem"])) / 1048576.0
        ncpus = int(res.get("ncpus", 1)) or 1
        if gb > MAX_CHUNK_MEM_GB:
            e.reject("chunk mem=%s is larger than the biggest node (%d GB); this "
                     "job could never run." % (res["mem"], MAX_CHUNK_MEM_GB))
        if queue not in HIMEM_QUEUES and gb / ncpus > MAX_GB_PER_CPU:
            e.reject("chunk asks for %.1f GB per core; the limit is %.1f GB. "
                     "Request more ncpus or submit to queue %s."
                     % (gb / ncpus, MAX_GB_PER_CPU,
                        HIMEM_QUEUES[0] if HIMEM_QUEUES else "a high-memory queue"))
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
| `MAX_GB_PER_CPU` | `8.0` | Highest memory per core allowed outside the exempt queues, in GB. |
| `MAX_CHUNK_MEM_GB` | `1024` | Memory of the largest node: no single chunk may ask for more. |
| `HIMEM_QUEUES` | `['himem']` | Queues where the per-core ratio is not enforced. |

## Install

```
qmgr -c "create hook cap_memory_per_cpu"
qmgr -c "set hook cap_memory_per_cpu event = queuejob"
qmgr -c "import hook cap_memory_per_cpu application/x-python default cap-memory-per-cpu.py"
qmgr -c "set hook cap_memory_per_cpu enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Old-style requests without select are not checked; combine with a hook that requires select syntax.

{% endraw %}
