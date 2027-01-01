---
layout: script
title: "Check GPU health on the node before a PBS job starts"
seo_title: "Check GPU health on the node before a PBS job starts"
description: "PBS execjob_begin hook that runs nvidia-smi before a GPU job starts; if the GPUs do not answer or some are missing it offlines the node and requeues."
summary: "A GPU that has fallen off the bus makes every job sent to that node fail in its first seconds, and the scheduler keeps sending more. This hook tests the GPUs first, takes the node out and puts the job back in the queue."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "PBS execjob_begin hook"
code_language: python
filename: "check-gpus-before-job.py"
download: /assets/pbs-hooks/check-gpus-before-job.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs gpu health check", "pbs nvidia-smi prologue", "pbs offline node bad gpu", "pbs requeue job gpu failure"]
related:
  - { slug: publish-gpu-health, title: "Publish GPU health as a PBS node resource" }
  - { slug: kill-leftover-gpu-processes, title: "Kill a PBS job's leftover GPU processes at job end" }
  - { slug: detect-gpu-count-at-startup, title: "Set a PBS node's GPU count when MoM starts" }
  - { slug: set-gpu-exclusive-process-mode, title: "Set GPUs to exclusive-process mode for PBS jobs" }
  - { slug: check-filesystems-before-job, title: "Check required filesystems before a PBS job starts" }
---
{% raw %}
## What it does

- Skips jobs that request no GPUs.
- Runs nvidia-smi and counts the GPUs that answer.
- If the command fails or fewer GPUs answer than the vnode advertises, marks the node offline with a comment, flags the job for rerun and rejects the start.

## The script

[Download check-gpus-before-job.py](/assets/pbs-hooks/check-gpus-before-job.py){: .download-link} 93 lines, Python 3.

```python
# check-gpus-before-job.py - Check GPU health on the node before a PBS job starts
#
# A GPU that has fallen off the bus makes every job sent to that node fail in
# its first seconds, and the scheduler keeps sending more. This hook tests the
# GPUs first, takes the node out and puts the job back in the queue.
#
# Hook event: execjob_begin
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Path to nvidia-smi.
NVIDIA_SMI = '/usr/bin/nvidia-smi'
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'gpu-check: '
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
    job = e.job
    if not _rl(job, "ngpus"):
        e.accept()
    me = pbs.get_local_nodename()
    expected = 0
    if me in e.vnode_list:
        try:
            expected = int(e.vnode_list[me].resources_available["ngpus"] or 0)
        except Exception:
            expected = 0
    rows = _smi("index")
    if rows is None:
        reason = "nvidia-smi failed"
    elif len(rows) < max(expected, 1):
        reason = "%d of %d GPUs answer" % (len(rows), expected)
    else:
        e.accept()
    _offline(e, reason)
    job.rerun()
    e.reject("%s on %s; job requeued" % (reason, me))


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
| `COMMENT_PREFIX` | `gpu-check: ` | Prefix of the vnode comment set when the node is offlined. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource ngpus type=long,flag=nh"
qmgr -c "create hook check_gpus_before_job"
qmgr -c "set hook check_gpus_before_job event = execjob_begin"
qmgr -c "set hook check_gpus_before_job alarm = 60"
qmgr -c "import hook check_gpus_before_job application/x-python default check-gpus-before-job.py"
qmgr -c "set hook check_gpus_before_job enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- On a multi-vnode host the GPU count may live on child vnodes rather than the natural vnode; the check then only verifies that at least one GPU answers.
- nvidia-smi can take several seconds on a busy node; the install sets a 60 second hook alarm.

{% endraw %}
