---
layout: script
title: "Flag PBS nodes that are busy but run no jobs"
seo_title: "Flag PBS nodes that are busy but run no jobs"
description: "PBS exechost_periodic hook that compares the node's load average with the jobs MoM knows about and logs nodes with high load and no jobs."
summary: "A node with a load of 40 and no jobs is running something that escaped the batch system: leftover processes, a user logged in over ssh, or a runaway daemon. The next job placed there will run slowly for no visible reason."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: health-load
category_title: "Node health and custom resources"
kind_label: "PBS exechost_periodic hook"
code_language: python
filename: "detect-load-without-jobs.py"
download: /assets/pbs-hooks/detect-load-without-jobs.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs node high load no jobs", "pbs stray processes detect", "pbs load average hook", "pbs slow node diagnose"]
related:
  - { slug: kill-stray-user-processes, title: "Kill processes a PBS job left behind on the node" }
  - { slug: offline-node-on-failed-health-check, title: "Run a health script from PBS MoM and offline bad nodes" }
  - { slug: publish-scratch-free-space, title: "Publish free local scratch space as a PBS resource" }
  - { slug: publish-kernel-version, title: "Publish each PBS node's kernel version as a resource" }
  - { slug: require-select-syntax, title: "Reject old nodes= and ncpus= PBS requests" }
---
{% raw %}
## What it does

- Reads the 5-minute load average from /proc/loadavg.
- Counts the jobs in the event's job list.
- When load is above IDLE_LOAD_LIMIT with no jobs, logs a warning and publishes load_ok=False; otherwise publishes load_ok=True.

## The script

[Download detect-load-without-jobs.py](/assets/pbs-hooks/detect-load-without-jobs.py){: .download-link} 47 lines, Python 3.

```python
# detect-load-without-jobs.py - Flag PBS nodes that are busy but run no jobs
#
# A node with a load of 40 and no jobs is running something that escaped the
# batch system: leftover processes, a user logged in over ssh, or a runaway
# daemon. The next job placed there will run slowly for no visible reason.
#
# Hook event: exechost_periodic
# Needs site-defined custom resource(s): load_ok
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Load average a node with no jobs should stay under.
IDLE_LOAD_LIMIT = 2.0
# File to read the load average from.
LOADAVG = '/proc/loadavg'
# ------------------------------------------------------------ END CONFIG


def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    try:
        with open(LOADAVG) as fh:
            load5 = float(fh.read().split()[1])
    except (IOError, OSError, ValueError, IndexError):
        e.accept()
    busy_without_jobs = len(e.job_list.keys()) == 0 and load5 > IDLE_LOAD_LIMIT
    e.vnode_list[me].resources_available["load_ok"] = not busy_without_jobs
    if busy_without_jobs:
        pbs.logmsg(pbs.LOG_WARNING, "%s: %s has load %.1f but no jobs"
                   % (e.hook_name, me, load5))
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
| `IDLE_LOAD_LIMIT` | `2.0` | Load average a node with no jobs should stay under. |
| `LOADAVG` | `/proc/loadavg` | File to read the load average from. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource load_ok type=boolean,flag=h"
qmgr -c "create hook detect_load_without_jobs"
qmgr -c "set hook detect_load_without_jobs event = exechost_periodic"
qmgr -c "set hook detect_load_without_jobs freq = 300"
qmgr -c "import hook detect_load_without_jobs application/x-python default detect-load-without-jobs.py"
qmgr -c "set hook detect_load_without_jobs enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Just after a large job ends the 5-minute average is still high; expect one warning per node then, or raise the hook frequency interval.

{% endraw %}
