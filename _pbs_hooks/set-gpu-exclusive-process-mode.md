---
layout: script
title: "Set GPUs to exclusive-process mode for PBS jobs"
seo_title: "Set GPUs to exclusive-process mode for PBS jobs"
description: "PBS execjob_begin and execjob_end hook that switches node GPUs to EXCLUSIVE_PROCESS compute mode while a job runs and back to DEFAULT when it ends."
summary: "In the default compute mode several processes can open the same GPU, so a stray process silently shares it with the job. Exclusive-process mode makes the second process fail instead, which exposes leaks immediately."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "PBS execjob_begin and execjob_end hook"
code_language: python
filename: "set-gpu-exclusive-process-mode.py"
download: /assets/pbs-hooks/set-gpu-exclusive-process-mode.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs gpu exclusive process", "nvidia-smi compute mode pbs", "pbs gpu shared by two jobs", "pbs gpu isolation"]
related:
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
  - { slug: kill-leftover-gpu-processes, title: "Kill a PBS job's leftover GPU processes at job end" }
  - { slug: cap-gpus-per-job, title: "Cap GPUs per job and per chunk in PBS" }
  - { slug: require-gpu-request-in-gpu-queue, title: "Keep CPU-only jobs out of the PBS GPU queue" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route PBS jobs that request GPUs to the GPU queue" }
---
{% raw %}
## What it does

- Acts only on jobs that request GPUs and only in queues listed in QUEUES.
- At job begin, runs nvidia-smi -c EXCLUSIVE_PROCESS.
- At job end, runs nvidia-smi -c DEFAULT.

## The script

[Download set-gpu-exclusive-process-mode.py](/assets/pbs-hooks/set-gpu-exclusive-process-mode.py){: .download-link} 63 lines, Python 3.

```python
# set-gpu-exclusive-process-mode.py - Set GPUs to exclusive-process mode for PBS jobs
#
# In the default compute mode several processes can open the same GPU, so a
# stray process silently shares it with the job. Exclusive-process mode makes
# the second process fail instead, which exposes leaks immediately.
#
# Hook event: execjob_begin,execjob_end
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to nvidia-smi.
NVIDIA_SMI = '/usr/bin/nvidia-smi'
# Queues whose GPU nodes run one job at a time.
QUEUES = ['gpu']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _run(cmd, timeout=20):
    """Run a command, return (exit_code, stdout). Never raises."""
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout,
                           universal_newlines=True)
        return p.returncode, p.stdout
    except Exception as exc:
        return 127, str(exc)


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue not in QUEUES or not _rl(job, "ngpus"):
        e.accept()
    mode = "EXCLUSIVE_PROCESS" if e.type == pbs.EXECJOB_BEGIN else "DEFAULT"
    rc, out = _run([NVIDIA_SMI, "-c", mode])
    if rc != 0:
        pbs.logjobmsg(str(job.id), "%s: nvidia-smi -c %s failed: %s"
                      % (e.hook_name, mode, out.strip()[:200]))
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
| `QUEUES` | `['gpu']` | Queues whose GPU nodes run one job at a time. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource ngpus type=long,flag=nh"
qmgr -c "create hook set_gpu_exclusive_process_mode"
qmgr -c "set hook set_gpu_exclusive_process_mode event = \"execjob_begin,execjob_end\""
qmgr -c "set hook set_gpu_exclusive_process_mode alarm = 60"
qmgr -c "import hook set_gpu_exclusive_process_mode application/x-python default set-gpu-exclusive-process-mode.py"
qmgr -c "set hook set_gpu_exclusive_process_mode enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The mode is set for every GPU on the node, so use it only where a node runs one GPU job at a time.
- MPS and some multi-process frameworks need the GPU shared between processes; exclude those queues.

{% endraw %}
