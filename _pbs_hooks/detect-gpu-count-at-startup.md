---
layout: script
title: "Set a PBS node's GPU count when MoM starts"
seo_title: "Set a PBS node's GPU count when MoM starts"
description: "PBS exechost_startup hook that counts GPUs with nvidia-smi when MoM starts and sets resources_available.ngpus and gpu_model on the local vnode."
summary: "Hand-maintained ngpus values drift from reality after hardware swaps, and a node that advertises a GPU it no longer has fails jobs. This hook sets the count from what the driver reports at MoM start."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "PBS exechost_startup hook"
code_language: python
filename: "detect-gpu-count-at-startup.py"
download: /assets/pbs-hooks/detect-gpu-count-at-startup.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs ngpus automatic", "pbs exechost_startup hook", "pbs gpu count wrong", "pbs set resources_available from hook"]
related:
  - { slug: publish-gpu-health, title: "Publish GPU health as a PBS node resource" }
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
  - { slug: publish-kernel-version, title: "Publish each PBS node's kernel version as a resource" }
  - { slug: set-gpu-exclusive-process-mode, title: "Set GPUs to exclusive-process mode for PBS jobs" }
  - { slug: reject-oversized-chunks, title: "Reject PBS chunks larger than any node" }
---
{% raw %}
## What it does

- Runs nvidia-smi and reads the name of each GPU.
- Sets resources_available.ngpus to the number found, including zero when KEEP_ZERO is True.
- Sets gpu_model to the model of the first GPU, with spaces replaced by underscores.

## The script

[Download detect-gpu-count-at-startup.py](/assets/pbs-hooks/detect-gpu-count-at-startup.py){: .download-link} 69 lines, Python 3.

```python
# detect-gpu-count-at-startup.py - Set a PBS node's GPU count when MoM starts
#
# Hand-maintained ngpus values drift from reality after hardware swaps, and a
# node that advertises a GPU it no longer has fails jobs. This hook sets the
# count from what the driver reports at MoM start.
#
# Hook event: exechost_startup
# Needs site-defined custom resource(s): ngpus, gpu_model
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to nvidia-smi.
NVIDIA_SMI = '/usr/bin/nvidia-smi'
# Also set ngpus=0 on nodes where nvidia-smi is missing or fails.
KEEP_ZERO = False
# ------------------------------------------------------------ END CONFIG


def _run(cmd, timeout=20):
    """Run a command, return (exit_code, stdout). Never raises."""
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout,
                           universal_newlines=True)
        return p.returncode, p.stdout
    except Exception as exc:
        return 127, str(exc)


def _smi(fields):
    """Query nvidia-smi; return a list of rows (lists of strings) or None."""
    rc, out = _run([NVIDIA_SMI, "--query-gpu=" + fields,
                    "--format=csv,noheader,nounits"])
    if rc != 0:
        return None
    return [[c.strip() for c in line.split(",")] for line in out.splitlines()
            if line.strip()]


def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    vn = e.vnode_list[me]
    rows = _smi("name")
    if rows is None:
        if KEEP_ZERO:
            vn.resources_available["ngpus"] = 0
        e.accept()
    vn.resources_available["ngpus"] = len(rows)
    if rows:
        vn.resources_available["gpu_model"] = rows[0][0].replace(" ", "_")
    pbs.logmsg(pbs.LOG_DEBUG, "%s: %s has %d GPUs" % (e.hook_name, me, len(rows)))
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
| `NVIDIA_SMI` | `/usr/bin/nvidia-smi` | Path to nvidia-smi. |
| `KEEP_ZERO` | `False` | Also set ngpus=0 on nodes where nvidia-smi is missing or fails. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource ngpus type=long,flag=nh"
# once, if the custom resource does not exist yet:
qmgr -c "create resource gpu_model type=string,flag=h"
qmgr -c "create hook detect_gpu_count_at_startup"
qmgr -c "set hook detect_gpu_count_at_startup event = exechost_startup"
qmgr -c "set hook detect_gpu_count_at_startup alarm = 60"
qmgr -c "import hook detect_gpu_count_at_startup application/x-python default detect-gpu-count-at-startup.py"
qmgr -c "set hook detect_gpu_count_at_startup enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- If the cgroups hook manages GPUs on your nodes it already discovers devices; do not run both.
- Values set by a hook override qmgr settings until changed again.

{% endraw %}
