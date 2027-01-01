---
layout: script
title: "Remove stale scratch directories when PBS MoM starts"
seo_title: "Remove stale scratch directories when PBS MoM starts"
description: "PBS exechost_startup hook that deletes per-job scratch directories older than a set age when MoM starts, catching what crashed jobs left behind."
summary: "When a node crashes or MoM is killed, the end-of-job cleanup never runs and scratch directories pile up. This hook sweeps old ones each time MoM starts."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: node-setup-cleanup
category_title: "Node setup and cleanup"
kind_label: "PBS exechost_startup hook"
code_language: python
filename: "clean-old-scratch-at-startup.py"
download: /assets/pbs-hooks/clean-old-scratch-at-startup.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs stale scratch cleanup", "pbs exechost_startup hook", "pbs node local disk full", "pbs orphan job directories"]
related:
  - { slug: remove-job-scratch-dir, title: "Remove the per-job scratch directory when a PBS job ends" }
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory on PBS nodes" }
  - { slug: publish-scratch-free-space, title: "Publish free local scratch space as a PBS resource" }
  - { slug: kill-stray-user-processes, title: "Kill processes a PBS job left behind on the node" }
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
---
{% raw %}
## What it does

- Lists the entries directly under SCRATCH_ROOT.
- Skips symbolic links, names in KEEP and anything modified within MAX_AGE_DAYS.
- Removes the rest and logs a count.

## The script

[Download clean-old-scratch-at-startup.py](/assets/pbs-hooks/clean-old-scratch-at-startup.py){: .download-link} 57 lines, Python 3.

```python
# clean-old-scratch-at-startup.py - Remove stale scratch directories when PBS MoM starts
#
# When a node crashes or MoM is killed, the end-of-job cleanup never runs and
# scratch directories pile up. This hook sweeps old ones each time MoM starts.
#
# Hook event: exechost_startup
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import shutil
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Node-local directory that holds per-job directories.
SCRATCH_ROOT = '/local/scratch'
# Only remove directories not modified for this long. Keep it above your
# longest walltime.
MAX_AGE_DAYS = 14
# Entry names never removed.
KEEP = ['lost+found']
# ------------------------------------------------------------ END CONFIG


def main(e):
    removed = 0
    cutoff = time.time() - MAX_AGE_DAYS * 86400
    try:
        names = os.listdir(SCRATCH_ROOT)
    except OSError:
        e.accept()
    for name in names:
        path = os.path.join(SCRATCH_ROOT, name)
        if name in KEEP or os.path.islink(path) or not os.path.isdir(path):
            continue
        try:
            if os.stat(path).st_mtime < cutoff:
                shutil.rmtree(path)
                removed += 1
        except OSError:
            pass
    if removed:
        pbs.logmsg(pbs.LOG_DEBUG, "%s: removed %d stale scratch directories"
                   % (e.hook_name, removed))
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
| `SCRATCH_ROOT` | `/local/scratch` | Node-local directory that holds per-job directories. |
| `MAX_AGE_DAYS` | `14` | Only remove directories not modified for this long. Keep it above your longest walltime. |
| `KEEP` | `['lost+found']` | Entry names never removed. |

## Install

```
qmgr -c "create hook clean_old_scratch_at_startup"
qmgr -c "set hook clean_old_scratch_at_startup event = exechost_startup"
qmgr -c "set hook clean_old_scratch_at_startup alarm = 600"
qmgr -c "import hook clean_old_scratch_at_startup application/x-python default clean-old-scratch-at-startup.py"
qmgr -c "set hook clean_old_scratch_at_startup enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- MoM can be restarted while jobs keep running; the age test is the only protection for their directories, so do not lower MAX_AGE_DAYS below the longest job.

{% endraw %}
