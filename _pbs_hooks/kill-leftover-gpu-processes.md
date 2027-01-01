---
layout: script
title: "Kill a PBS job's leftover GPU processes at job end"
seo_title: "Kill a PBS job's leftover GPU processes at job end"
description: "PBS execjob_end hook that finds processes still holding GPU memory whose environment carries the ended job's ID and kills them, freeing the GPU."
summary: "Processes that detach from the job can survive it and keep GPU memory allocated, so the next job on that GPU fails with out-of-memory. This hook removes only the processes that belong to the job that just ended."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "PBS execjob_end hook"
code_language: python
filename: "kill-leftover-gpu-processes.py"
download: /assets/pbs-hooks/kill-leftover-gpu-processes.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs gpu memory not freed", "pbs zombie gpu process", "pbs epilogue kill gpu processes", "cuda out of memory after previous job"]
related:
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
  - { slug: kill-stray-user-processes, title: "Kill processes a PBS job left behind on the node" }
  - { slug: publish-gpu-health, title: "Publish GPU health as a PBS node resource" }
  - { slug: detect-gpu-count-at-startup, title: "Set a PBS node's GPU count when MoM starts" }
---
{% raw %}
## What it does

- Lists the PIDs of compute processes on the GPUs with nvidia-smi.
- Reads each PID's environment from /proc and keeps those whose PBS_JOBID equals the ending job.
- Sends SIGKILL to those PIDs and logs what was killed.

## The script

[Download kill-leftover-gpu-processes.py](/assets/pbs-hooks/kill-leftover-gpu-processes.py){: .download-link} 75 lines, Python 3.

```python
# kill-leftover-gpu-processes.py - Kill a PBS job's leftover GPU processes at job end
#
# Processes that detach from the job can survive it and keep GPU memory
# allocated, so the next job on that GPU fails with out-of-memory. This hook
# removes only the processes that belong to the job that just ended.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import signal
import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to nvidia-smi.
NVIDIA_SMI = '/usr/bin/nvidia-smi'
# Location of procfs.
PROC = '/proc'
# Log the processes that would be killed without killing them.
DRY_RUN = False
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


def _job_of(pid):
    try:
        with open(os.path.join(PROC, str(pid), "environ"), "rb") as fh:
            for item in fh.read().split(b"\0"):
                if item.startswith(b"PBS_JOBID="):
                    return item.split(b"=", 1)[1].decode("ascii", "replace")
    except (IOError, OSError):
        pass
    return None


def main(e):
    jid = str(e.job.id)
    rc, out = _run([NVIDIA_SMI, "--query-compute-apps=pid",
                    "--format=csv,noheader"])
    if rc != 0:
        e.accept()  # no GPUs here, or the driver is not loaded
    for tok in out.split():
        if not tok.isdigit() or _job_of(tok) != jid:
            continue
        pbs.logjobmsg(jid, "%s: %s leftover GPU process %s"
                      % (e.hook_name, "would kill" if DRY_RUN else "killing", tok))
        if not DRY_RUN:
            try:
                os.kill(int(tok), signal.SIGKILL)
            except OSError:
                pass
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
| `PROC` | `/proc` | Location of procfs. |
| `DRY_RUN` | `False` | Log the processes that would be killed without killing them. |

## Install

```
qmgr -c "create hook kill_leftover_gpu_processes"
qmgr -c "set hook kill_leftover_gpu_processes event = execjob_end"
qmgr -c "set hook kill_leftover_gpu_processes alarm = 60"
qmgr -c "import hook kill_leftover_gpu_processes application/x-python default kill-leftover-gpu-processes.py"
qmgr -c "set hook kill_leftover_gpu_processes enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- A process that clears its environment is not recognised; the cgroups hook remains the reliable way to contain job processes.
- execjob_end runs on every node of the job, so each node cleans its own GPUs.

{% endraw %}
