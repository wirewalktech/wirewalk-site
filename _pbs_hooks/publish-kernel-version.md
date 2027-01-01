---
layout: script
title: "Publish each PBS node's kernel version as a resource"
seo_title: "Publish each PBS node's kernel version as a resource"
description: "PBS exechost_startup hook that sets a kernel_version resource on the vnode from uname when MoM starts, so mixed-kernel rollouts can be tracked or selected."
summary: "During a rolling kernel or driver update some nodes run the old image and some the new. A resource carrying the kernel release lets you list who is on what and lets a job select the version it was built for."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: health-load
category_title: "Node health and custom resources"
kind_label: "PBS exechost_startup hook"
code_language: python
filename: "publish-kernel-version.py"
download: /assets/pbs-hooks/publish-kernel-version.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs kernel version resource", "pbs rolling update nodes", "pbs exechost_startup custom resource", "pbs select nodes by os version"]
related:
  - { slug: detect-gpu-count-at-startup, title: "Set a PBS node's GPU count when MoM starts" }
  - { slug: verify-node-memory-at-startup, title: "Offline PBS nodes that boot with missing memory" }
  - { slug: publish-scratch-free-space, title: "Publish free local scratch space as a PBS resource" }
  - { slug: flag-oom-killed-jobs, title: "Record when the kernel OOM killer hit a PBS job" }
  - { slug: publish-gpu-health, title: "Publish GPU health as a PBS node resource" }
---
{% raw %}
## What it does

- Reads the kernel release from os.uname().
- Sets resources_available.kernel_version on the local vnode.
- Logs the value once at MoM start.

## The script

[Download publish-kernel-version.py](/assets/pbs-hooks/publish-kernel-version.py){: .download-link} 43 lines, Python 3.

```python
# publish-kernel-version.py - Publish each PBS node's kernel version as a resource
#
# During a rolling kernel or driver update some nodes run the old image and
# some the new. A resource carrying the kernel release lets you list who is on
# what and lets a job select the version it was built for.
#
# Hook event: exechost_startup
# Needs site-defined custom resource(s): kernel_version
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Drop the trailing architecture, for example .x86_64, from the value.
STRIP_ARCH = True
# ------------------------------------------------------------ END CONFIG


def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    release = os.uname().release
    if STRIP_ARCH:
        for arch in (".x86_64", ".aarch64", ".ppc64le"):
            if release.endswith(arch):
                release = release[:-len(arch)]
    e.vnode_list[me].resources_available["kernel_version"] = release
    pbs.logmsg(pbs.LOG_DEBUG, "%s: %s kernel %s" % (e.hook_name, me, release))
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
| `STRIP_ARCH` | `True` | Drop the trailing architecture, for example .x86_64, from the value. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource kernel_version type=string,flag=h"
qmgr -c "create hook publish_kernel_version"
qmgr -c "set hook publish_kernel_version event = exechost_startup"
qmgr -c "import hook publish_kernel_version application/x-python default publish-kernel-version.py"
qmgr -c "set hook publish_kernel_version enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 2 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
