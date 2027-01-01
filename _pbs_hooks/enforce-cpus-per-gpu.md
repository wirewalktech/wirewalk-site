---
layout: script
title: "Enforce a CPU-to-GPU ratio in PBS GPU requests"
seo_title: "Enforce a CPU-to-GPU ratio in PBS GPU requests"
description: "PBS queuejob hook that rejects GPU chunks asking for more cores per GPU than the node ratio allows, so GPUs are not stranded without cores."
summary: "A chunk that takes one GPU and most of a node's cores leaves the node's other GPUs with no cores to serve them. This hook keeps core requests in proportion to GPU requests."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "PBS queuejob hook"
code_language: python
filename: "enforce-cpus-per-gpu.py"
download: /assets/pbs-hooks/enforce-cpus-per-gpu.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs cpus per gpu", "pbs gpu cpu ratio", "pbs stranded gpus", "pbs ngpus ncpus policy"]
related:
  - { slug: cap-gpus-per-job, title: "Cap GPUs per job and per chunk in PBS" }
  - { slug: require-gpu-request-in-gpu-queue, title: "Keep CPU-only jobs out of the PBS GPU queue" }
  - { slug: cap-memory-per-cpu, title: "Cap memory per CPU in PBS job requests" }
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
  - { slug: require-select-syntax, title: "Reject old nodes= and ncpus= PBS requests" }
---
{% raw %}
## What it does

- Looks at each select chunk that requests ngpus.
- Computes ncpus divided by ngpus for the chunk.
- Rejects chunks above MAX_CPUS_PER_GPU, and optionally chunks below MIN_CPUS_PER_GPU.

## The script

[Download enforce-cpus-per-gpu.py](/assets/pbs-hooks/enforce-cpus-per-gpu.py){: .download-link} 69 lines, Python 3.

```python
# enforce-cpus-per-gpu.py - Enforce a CPU-to-GPU ratio in PBS GPU requests
#
# A chunk that takes one GPU and most of a node's cores leaves the node's
# other GPUs with no cores to serve them. This hook keeps core requests in
# proportion to GPU requests.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Most cores per GPU in a chunk (node cores divided by node GPUs).
MAX_CPUS_PER_GPU = 16
# Fewest cores per GPU in a chunk.
MIN_CPUS_PER_GPU = 1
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
    for _, res in _chunks(e.job):
        gpus = int(res.get("ngpus", 0))
        if gpus <= 0:
            continue
        ncpus = int(res.get("ncpus", 1))
        ratio = ncpus / float(gpus)
        if ratio > MAX_CPUS_PER_GPU:
            e.reject("chunk asks for %d cores with %d GPU(s); at most %d cores "
                     "per GPU are allowed." % (ncpus, gpus, MAX_CPUS_PER_GPU))
        if ratio < MIN_CPUS_PER_GPU:
            e.reject("chunk asks for %d cores with %d GPU(s); request at least "
                     "%d core(s) per GPU." % (ncpus, gpus, MIN_CPUS_PER_GPU))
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
| `MAX_CPUS_PER_GPU` | `16` | Most cores per GPU in a chunk (node cores divided by node GPUs). |
| `MIN_CPUS_PER_GPU` | `1` | Fewest cores per GPU in a chunk. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource ngpus type=long,flag=nh"
qmgr -c "create hook enforce_cpus_per_gpu"
qmgr -c "set hook enforce_cpus_per_gpu event = queuejob"
qmgr -c "import hook enforce_cpus_per_gpu application/x-python default enforce-cpus-per-gpu.py"
qmgr -c "set hook enforce_cpus_per_gpu enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
