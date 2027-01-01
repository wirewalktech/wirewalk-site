---
layout: script
title: "Publish GPU health as a PBS node resource"
seo_title: "Publish GPU health as a PBS node resource"
description: "PBS exechost_periodic hook that checks GPU temperature and uncorrected ECC errors with nvidia-smi and publishes a gpu_health value on the vnode."
summary: "GPU faults usually show up as rising ECC counts or temperatures before jobs start failing. This hook turns those readings into a node resource that admins can list and jobs can select on, and offlines nodes with hard errors."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "PBS exechost_periodic hook"
code_language: python
filename: "publish-gpu-health.py"
download: /assets/pbs-hooks/publish-gpu-health.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs gpu ecc errors", "pbs gpu temperature resource", "pbs exechost_periodic custom resource", "pbs gpu node health"]
related:
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
  - { slug: detect-gpu-count-at-startup, title: "Set a PBS node's GPU count when MoM starts" }
  - { slug: offline-node-on-failed-health-check, title: "Run a health script from PBS MoM and offline bad nodes" }
  - { slug: set-gpu-exclusive-process-mode, title: "Set GPUs to exclusive-process mode for PBS jobs" }
  - { slug: publish-kernel-version, title: "Publish each PBS node's kernel version as a resource" }
---
{% raw %}
## What it does

- Queries each GPU's temperature and uncorrected volatile ECC count.
- Sets resources_available.gpu_health to ok, hot or ecc, and gpu_temp to the hottest GPU.
- Offlines the node on ECC errors when OFFLINE_ON_ECC is True.

## The script

[Download publish-gpu-health.py](/assets/pbs-hooks/publish-gpu-health.py){: .download-link} 89 lines, Python 3.

```python
# publish-gpu-health.py - Publish GPU health as a PBS node resource
#
# GPU faults usually show up as rising ECC counts or temperatures before jobs
# start failing. This hook turns those readings into a node resource that
# admins can list and jobs can select on, and offlines nodes with hard errors.
#
# Hook event: exechost_periodic
# Needs site-defined custom resource(s): gpu_health, gpu_temp
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to nvidia-smi.
NVIDIA_SMI = '/usr/bin/nvidia-smi'
# Temperature above which a GPU is reported hot.
MAX_TEMP_C = 90
# Take the node offline when uncorrected ECC errors are present.
OFFLINE_ON_ECC = True
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'gpu-health: '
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
    rows = _smi("temperature.gpu,ecc.errors.uncorrected.volatile.total")
    if rows is None:
        e.accept()  # not a GPU node
    temps, ecc = [], 0
    for row in rows:
        if row[0].isdigit():
            temps.append(int(row[0]))
        if len(row) > 1 and row[1].isdigit():
            ecc += int(row[1])
    vn = e.vnode_list[me]
    hottest = max(temps) if temps else 0
    health = "ecc" if ecc else ("hot" if hottest > MAX_TEMP_C else "ok")
    vn.resources_available["gpu_health"] = health
    vn.resources_available["gpu_temp"] = hottest
    if ecc and OFFLINE_ON_ECC:
        _offline(e, "%d uncorrected ECC errors" % ecc)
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
| `MAX_TEMP_C` | `90` | Temperature above which a GPU is reported hot. |
| `OFFLINE_ON_ECC` | `True` | Take the node offline when uncorrected ECC errors are present. |
| `COMMENT_PREFIX` | `gpu-health: ` | Prefix of the vnode comment set when the node is offlined. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource gpu_health type=string,flag=h"
# once, if the custom resource does not exist yet:
qmgr -c "create resource gpu_temp type=long,flag=h"
qmgr -c "create hook publish_gpu_health"
qmgr -c "set hook publish_gpu_health event = exechost_periodic"
qmgr -c "set hook publish_gpu_health freq = 300"
qmgr -c "set hook publish_gpu_health alarm = 60"
qmgr -c "import hook publish_gpu_health application/x-python default publish-gpu-health.py"
qmgr -c "set hook publish_gpu_health enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- GPUs without ECC report [N/A]; those are treated as zero errors.
- Jobs only avoid unhealthy nodes if they select on it (for example -l select=1:ngpus=1:gpu_health=ok) or the node is offlined.

{% endraw %}
