---
layout: script
title: "Kill processes a PBS job left behind on the node"
seo_title: "Kill processes a PBS job left behind on the node"
description: "PBS execjob_end hook that finds processes still carrying the ended job's PBS_JOBID in their environment and kills them, so they cannot disturb later jobs."
summary: "Daemonized helpers and background tasks can outlive the job that started them and steal CPU and memory from the next job on the node. This hook removes whatever still belongs to the job that just ended."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: node-setup-cleanup
category_title: "Node setup and cleanup"
kind_label: "PBS execjob_end hook"
code_language: python
filename: "kill-stray-user-processes.py"
download: /assets/pbs-hooks/kill-stray-user-processes.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs kill leftover processes", "pbs epilogue cleanup processes", "pbs orphan processes after job", "pbs node dirty after job"]
related:
  - { slug: kill-leftover-gpu-processes, title: "Kill a PBS job's leftover GPU processes at job end" }
  - { slug: clean-user-files-in-tmp, title: "Clean a user's /tmp and /dev/shm files after PBS jobs" }
  - { slug: detect-load-without-jobs, title: "Flag PBS nodes that are busy but run no jobs" }
  - { slug: drop-page-cache-after-job, title: "Drop the page cache after whole-node PBS jobs" }
  - { slug: reject-oversized-chunks, title: "Reject PBS chunks larger than any node" }
---
{% raw %}
## What it does

- Scans /proc for processes owned by the job's user.
- Keeps those whose environment has PBS_JOBID equal to the ended job.
- Sends SIGKILL to each and logs the PIDs against the job.

## The script

[Download kill-stray-user-processes.py](/assets/pbs-hooks/kill-stray-user-processes.py){: .download-link} 85 lines, Python 3.

```python
# kill-stray-user-processes.py - Kill processes a PBS job left behind on the node
#
# Daemonized helpers and background tasks can outlive the job that started
# them and steal CPU and memory from the next job on the node. This hook
# removes whatever still belongs to the job that just ended.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pwd
import signal
import pbs

# ---------------------------------------------------------------- CONFIG
# Location of procfs.
PROC = '/proc'
# Never touch processes of users below this UID.
MIN_UID = 1000
# Log what would be killed without killing it.
DRY_RUN = False
# ------------------------------------------------------------ END CONFIG


def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]


def _env_jobid(pid):
    try:
        with open(os.path.join(PROC, pid, "environ"), "rb") as fh:
            for item in fh.read().split(b"\0"):
                if item.startswith(b"PBS_JOBID="):
                    return item.split(b"=", 1)[1].decode("ascii", "replace")
    except (IOError, OSError):
        pass
    return None


def main(e):
    job = e.job
    jid = str(job.id)
    try:
        uid = pwd.getpwnam(_owner(job)).pw_uid
    except KeyError:
        e.accept()
    if uid < MIN_UID:
        e.accept()
    victims = []
    for pid in os.listdir(PROC):
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        try:
            if os.stat(os.path.join(PROC, pid)).st_uid != uid:
                continue
        except OSError:
            continue
        if _env_jobid(pid) == jid:
            victims.append(int(pid))
    for pid in victims:
        if not DRY_RUN:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
    if victims:
        pbs.logjobmsg(jid, "%s: %s leftover processes: %s"
                      % (e.hook_name, "found" if DRY_RUN else "killed",
                         " ".join(str(p) for p in victims)))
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
| `PROC` | `/proc` | Location of procfs. |
| `MIN_UID` | `1000` | Never touch processes of users below this UID. |
| `DRY_RUN` | `False` | Log what would be killed without killing it. |

## Install

```
qmgr -c "create hook kill_stray_user_processes"
qmgr -c "set hook kill_stray_user_processes event = execjob_end"
qmgr -c "import hook kill_stray_user_processes application/x-python default kill-stray-user-processes.py"
qmgr -c "set hook kill_stray_user_processes enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Processes that wipe their environment are not found. The PBS cgroups hook is the dependable way to track and kill job processes; use this where cgroups are not in use.
- Sessions started by ssh outside PBS carry no PBS_JOBID and are deliberately left alone.

{% endraw %}
