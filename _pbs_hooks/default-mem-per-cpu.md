---
layout: script
title: "Fill in PBS memory from cores when none is requested"
seo_title: "Fill in PBS memory from cores when none is requested"
description: "PBS queuejob hook that adds mem to every select chunk lacking one, sized as a fixed amount per requested core, so memory is always scheduled."
summary: "Users who only think in cores submit chunks with no memory, and the scheduler then packs them as if they use none. This hook gives each such chunk a proportional share of node memory."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS queuejob hook"
code_language: python
filename: "default-mem-per-cpu.py"
download: /assets/pbs-hooks/default-mem-per-cpu.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs default memory per core", "pbs default_chunk mem", "pbs mem per cpu hook", "pbs select add mem"]
related:
  - { slug: require-memory-request, title: "Require a memory request on every PBS job" }
  - { slug: cap-memory-per-cpu, title: "Cap memory per CPU in PBS job requests" }
  - { slug: default-walltime-by-queue, title: "Set a default PBS walltime per queue" }
  - { slug: default-place-by-queue, title: "Set a default PBS place spec per queue" }
  - { slug: cap-total-cores-per-job, title: "Cap the total cores a single PBS job can request" }
---
{% raw %}
## What it does

- Parses the select statement chunk by chunk.
- For chunks without mem, adds mem equal to ncpus times MB_PER_CPU.
- Rewrites Resource_List.select, or sets job-wide mem for old-style requests.

## The script

[Download default-mem-per-cpu.py](/assets/pbs-hooks/default-mem-per-cpu.py){: .download-link} 62 lines, Python 3.

```python
# default-mem-per-cpu.py - Fill in PBS memory from cores when none is requested
#
# Users who only think in cores submit chunks with no memory, and the
# scheduler then packs them as if they use none. This hook gives each such
# chunk a proportional share of node memory.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Memory to assign per requested core, in MB. Use node memory divided by node
# cores, minus headroom.
MB_PER_CPU = 3800
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def main(e):
    job = e.job
    sel = _rl(job, "select")
    if sel is None:
        if _rl(job, "mem") is None and _rl(job, "ncpus") is not None:
            job.Resource_List["mem"] = pbs.size("%dmb" % (int(_rl(job, "ncpus")) * MB_PER_CPU))
        e.accept()
    out, changed = [], False
    for part in str(sel).split("+"):
        fields = part.split(":")
        names = [f.split("=", 1)[0] for f in fields if "=" in f]
        if "mem" not in names:
            ncpus = 1
            for f in fields:
                if f.startswith("ncpus="):
                    ncpus = int(f.split("=", 1)[1])
            if fields == [part] and part.isdigit():
                fields.append("ncpus=1")
            fields.append("mem=%dmb" % (ncpus * MB_PER_CPU))
            changed = True
        out.append(":".join(fields))
    if changed:
        job.Resource_List["select"] = pbs.select("+".join(out))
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
| `MB_PER_CPU` | `3800` | Memory to assign per requested core, in MB. Use node memory divided by node cores, minus headroom. |

## Install

```
qmgr -c "create hook default_mem_per_cpu"
qmgr -c "set hook default_mem_per_cpu event = queuejob"
qmgr -c "import hook default_mem_per_cpu application/x-python default default-mem-per-cpu.py"
qmgr -c "set hook default_mem_per_cpu enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- default_chunk.mem on the server or queue gives a fixed per-chunk default without a hook; this hook is for a default that scales with ncpus.

{% endraw %}
