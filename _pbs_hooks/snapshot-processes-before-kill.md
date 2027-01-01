---
layout: script
title: "Save a process snapshot before PBS kills a job"
seo_title: "Save a process snapshot before PBS kills a job"
description: "PBS execjob_preterm hook that records the job owner's process list on the node just before PBS terminates the job, to help explain walltime kills."
summary: "When a job is killed at its walltime the user asks what it was doing, and by then the processes are gone. This hook saves a ps listing of the user's processes at the moment PBS is about to terminate the job."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: node-setup-cleanup
category_title: "Node setup and cleanup"
kind_label: "PBS execjob_preterm hook"
code_language: python
filename: "snapshot-processes-before-kill.py"
download: /assets/pbs-hooks/snapshot-processes-before-kill.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs execjob_preterm hook", "pbs job killed walltime diagnose", "pbs what was job doing when killed", "pbs qdel hook"]
related:
  - { slug: append-usage-summary-to-job-output, title: "Append a resource usage summary to PBS job output" }
  - { slug: flag-oom-killed-jobs, title: "Record when the kernel OOM killer hit a PBS job" }
  - { slug: kill-stray-user-processes, title: "Kill processes a PBS job left behind on the node" }
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory on PBS nodes" }
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
---
{% raw %}
## What it does

- Fires when a job is about to be terminated by qdel or a limit.
- Runs ps for the job's user and writes the output to SNAPSHOT_DIR/<jobid>.<node>.txt.
- Always accepts, so the termination goes ahead.

## The script

[Download snapshot-processes-before-kill.py](/assets/pbs-hooks/snapshot-processes-before-kill.py){: .download-link} 64 lines, Python 3.

```python
# snapshot-processes-before-kill.py - Save a process snapshot before PBS kills a job
#
# When a job is killed at its walltime the user asks what it was doing, and by
# then the processes are gone. This hook saves a ps listing of the user's
# processes at the moment PBS is about to terminate the job.
#
# Hook event: execjob_preterm
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Directory for snapshot files (on each node, or shared).
SNAPSHOT_DIR = '/var/spool/pbs/site/preterm'
# Path to ps.
PS = '/bin/ps'
# ------------------------------------------------------------ END CONFIG


def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]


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
    user = _owner(job)
    rc, out = _run([PS, "-u", user, "-o", "pid,ppid,stat,etime,pcpu,rss,args"], 10)
    try:
        if not os.path.isdir(SNAPSHOT_DIR):
            os.makedirs(SNAPSHOT_DIR, 0o750)
        name = "%s.%s.txt" % (job.id, pbs.get_local_nodename())
        with open(os.path.join(SNAPSHOT_DIR, name), "w") as fh:
            fh.write(out if rc == 0 else "ps failed: %s\n" % out)
    except (IOError, OSError) as exc:
        pbs.logjobmsg(str(job.id), "%s: cannot save snapshot: %s" % (e.hook_name, exc))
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
| `SNAPSHOT_DIR` | `/var/spool/pbs/site/preterm` | Directory for snapshot files (on each node, or shared). |
| `PS` | `/bin/ps` | Path to ps. |

## Install

```
qmgr -c "create hook snapshot_processes_before_kill"
qmgr -c "set hook snapshot_processes_before_kill event = execjob_preterm"
qmgr -c "import hook snapshot_processes_before_kill application/x-python default snapshot-processes-before-kill.py"
qmgr -c "set hook snapshot_processes_before_kill enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Snapshots are not cleaned up; add a tmpwatch or cron job for SNAPSHOT_DIR.

{% endraw %}
