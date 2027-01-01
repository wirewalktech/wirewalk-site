---
layout: script
title: "Reject old nodes= and ncpus= PBS requests"
seo_title: "Reject old nodes= and ncpus= PBS requests"
description: "PBS queuejob hook that rejects the deprecated -l nodes= and bare -l ncpus= forms and tells users to write an explicit select and place request."
summary: "Old-style requests are converted by the server with rules most users do not know, and the result often differs from what they meant. Requiring select makes the request explicit and lets other hooks inspect it reliably."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "require-select-syntax.py"
download: /assets/pbs-hooks/require-select-syntax.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs nodes ppn deprecated", "pbs select syntax required", "pbs reject -l nodes", "pbs pro select place"]
related:
  - { slug: require-memory-request, title: "Require a memory request on every PBS job" }
  - { slug: reject-oversized-chunks, title: "Reject PBS chunks larger than any node" }
  - { slug: default-place-by-queue, title: "Set a default PBS place spec per queue" }
  - { slug: block-exclusive-placement, title: "Block place=excl on shared PBS queues" }
  - { slug: enforce-cpus-per-gpu, title: "Enforce a CPU-to-GPU ratio in PBS GPU requests" }
---
{% raw %}
## What it does

- Rejects any job that sets Resource_List.nodes.
- Rejects jobs that set job-wide ncpus or mem without a select statement when REQUIRE_SELECT is True.
- Accepts jobs that use select, and jobs with no resource request at all if ALLOW_EMPTY is True.

## The script

[Download require-select-syntax.py](/assets/pbs-hooks/require-select-syntax.py){: .download-link} 53 lines, Python 3.

```python
# require-select-syntax.py - Reject old nodes= and ncpus= PBS requests
#
# Old-style requests are converted by the server with rules most users do not
# know, and the result often differs from what they meant. Requiring select
# makes the request explicit and lets other hooks inspect it reliably.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Also reject bare -l ncpus= and -l mem= requests.
REQUIRE_SELECT = True
# Accept jobs that request no ncpus, mem or nodes at all (they get the
# defaults).
ALLOW_EMPTY = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def main(e):
    job = e.job
    hint = "Use: qsub -l select=<chunks>:ncpus=<n>:mem=<size> -l place=<pack|scatter>"
    if _rl(job, "nodes") is not None:
        e.reject("-l nodes= is not accepted here. " + hint)
    if _rl(job, "select") is not None:
        e.accept()
    bare = _rl(job, "ncpus") is not None or _rl(job, "mem") is not None
    if bare and REQUIRE_SELECT:
        e.reject("-l ncpus= and -l mem= without select are not accepted here. " + hint)
    if not bare and not ALLOW_EMPTY:
        e.reject("No resources requested. " + hint)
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
| `REQUIRE_SELECT` | `True` | Also reject bare -l ncpus= and -l mem= requests. |
| `ALLOW_EMPTY` | `True` | Accept jobs that request no ncpus, mem or nodes at all (they get the defaults). |

## Install

```
qmgr -c "create hook require_select_syntax"
qmgr -c "set hook require_select_syntax event = queuejob"
qmgr -c "import hook require_select_syntax application/x-python default require-select-syntax.py"
qmgr -c "set hook require_select_syntax enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Third-party tools and old workflow managers often still emit -l nodes=; announce the change before enabling.

{% endraw %}
