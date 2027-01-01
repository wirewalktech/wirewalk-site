---
layout: script
title: "Publish free local scratch space as a PBS resource"
seo_title: "Publish free local scratch space as a PBS resource"
description: "PBS exechost_periodic hook that measures free space on the node's local scratch filesystem, publishes it as a resource and offlines nearly full nodes."
summary: "Jobs that need local scratch fail when they land on a node whose disk is full of someone else's leftovers. Publishing the free space lets jobs ask for it and lets you see which nodes need cleaning."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: health-load
category_title: "Node health and custom resources"
kind_label: "PBS exechost_periodic hook"
code_language: python
filename: "publish-scratch-free-space.py"
download: /assets/pbs-hooks/publish-scratch-free-space.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs local scratch resource", "pbs disk space custom resource", "pbs exechost_periodic resources_available", "pbs node disk full"]
related:
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory on PBS nodes" }
  - { slug: clean-old-scratch-at-startup, title: "Remove stale scratch directories when PBS MoM starts" }
  - { slug: offline-node-on-failed-health-check, title: "Run a health script from PBS MoM and offline bad nodes" }
  - { slug: check-memory-errors, title: "Offline PBS nodes with uncorrectable memory errors" }
  - { slug: publish-gpu-health, title: "Publish GPU health as a PBS node resource" }
---
{% raw %}
## What it does

- Calls statvfs on SCRATCH_PATH.
- Sets resources_available.local_scratch_free on the local vnode, in whole megabytes.
- Offlines the node when free space is below MIN_FREE_GB and OFFLINE_WHEN_LOW is True.

## The script

[Download publish-scratch-free-space.py](/assets/pbs-hooks/publish-scratch-free-space.py){: .download-link} 61 lines, Python 3.

```python
# publish-scratch-free-space.py - Publish free local scratch space as a PBS resource
#
# Jobs that need local scratch fail when they land on a node whose disk is
# full of someone else's leftovers. Publishing the free space lets jobs ask
# for it and lets you see which nodes need cleaning.
#
# Hook event: exechost_periodic
# Needs site-defined custom resource(s): local_scratch_free
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Filesystem to measure.
SCRATCH_PATH = '/local/scratch'
# Below this much free space the node is considered unusable.
MIN_FREE_GB = 5
# Take the node offline when it is below the minimum.
OFFLINE_WHEN_LOW = False
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'scratch: '
# ------------------------------------------------------------ END CONFIG


def _offline(e, reason):
    """Mark this host's vnode offline with a comment the admins can grep."""
    me = pbs.get_local_nodename()
    if me in e.vnode_list:
        vn = e.vnode_list[me]
        vn.state = pbs.ND_OFFLINE
        vn.comment = "%s%s" % (COMMENT_PREFIX, reason)
    pbs.logmsg(pbs.LOG_WARNING, "%s: offlining %s: %s" % (e.hook_name, me, reason))


def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    try:
        st = os.statvfs(SCRATCH_PATH)
    except OSError:
        e.accept()
    free_mb = st.f_bavail * st.f_frsize // (1024 * 1024)
    e.vnode_list[me].resources_available["local_scratch_free"] = \
        pbs.size("%dmb" % free_mb)
    if OFFLINE_WHEN_LOW and free_mb < MIN_FREE_GB * 1024:
        _offline(e, "only %d MB free on %s" % (free_mb, SCRATCH_PATH))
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
| `SCRATCH_PATH` | `/local/scratch` | Filesystem to measure. |
| `MIN_FREE_GB` | `5` | Below this much free space the node is considered unusable. |
| `OFFLINE_WHEN_LOW` | `False` | Take the node offline when it is below the minimum. |
| `COMMENT_PREFIX` | `scratch: ` | Prefix of the vnode comment set when the node is offlined. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource local_scratch_free type=size,flag=h"
qmgr -c "create hook publish_scratch_free_space"
qmgr -c "set hook publish_scratch_free_space event = exechost_periodic"
qmgr -c "set hook publish_scratch_free_space freq = 300"
qmgr -c "import hook publish_scratch_free_space application/x-python default publish-scratch-free-space.py"
qmgr -c "set hook publish_scratch_free_space enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The value is a snapshot, not a reservation: two jobs can both be placed on a node because each saw enough free space.

{% endraw %}
