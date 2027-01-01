---
layout: script
title: "Record when the kernel OOM killer hit a PBS job"
seo_title: "Record when the kernel OOM killer hit a PBS job"
description: "PBS execjob_epilogue hook that reads the job's cgroup memory.events and logs a clear out-of-memory message against jobs the kernel OOM killer touched."
summary: "A job killed for memory usually just shows exit status 137 and the user assumes the node crashed. The cgroup keeps a count of OOM kills, and this hook turns that count into a message in the job's log and, optionally, its stderr."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: health-load
category_title: "Node health and custom resources"
kind_label: "PBS execjob_epilogue hook"
code_language: python
filename: "flag-oom-killed-jobs.py"
download: /assets/pbs-hooks/flag-oom-killed-jobs.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job oom killed", "pbs exit status 137", "pbs cgroup memory.events", "pbs job out of memory message"]
related:
  - { slug: append-usage-summary-to-job-output, title: "Append a resource usage summary to PBS job output" }
  - { slug: require-memory-request, title: "Require a memory request on every PBS job" }
  - { slug: snapshot-processes-before-kill, title: "Save a process snapshot before PBS kills a job" }
  - { slug: offline-node-on-failed-health-check, title: "Run a health script from PBS MoM and offline bad nodes" }
  - { slug: write-job-end-record, title: "Write a JSON record when each PBS job ends" }
---
{% raw %}
## What it does

- Builds the path of the job's cgroup memory.events file from a template.
- Reads the oom_kill counter.
- If it is above zero, logs a message against the job and appends a line to the job's stderr file on the primary host.

## The script

[Download flag-oom-killed-jobs.py](/assets/pbs-hooks/flag-oom-killed-jobs.py){: .download-link} 68 lines, Python 3.

```python
# flag-oom-killed-jobs.py - Record when the kernel OOM killer hit a PBS job
#
# A job killed for memory usually just shows exit status 137 and the user
# assumes the node crashed. The cgroup keeps a count of OOM kills, and this
# hook turns that count into a message in the job's log and, optionally, its
# stderr.
#
# Hook event: execjob_epilogue
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Path of memory.events for a job; {jobid} is replaced. Adjust to your cgroup
# layout.
EVENTS_TEMPLATE = '/sys/fs/cgroup/pbs_jobs.service/jobid/{jobid}/memory.events'
# Also tell the user in the job's stderr file.
WRITE_TO_STDERR = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def main(e):
    job = e.job
    jid = str(job.id)
    kills = 0
    try:
        with open(EVENTS_TEMPLATE.format(jobid=jid)) as fh:
            for line in fh:
                parts = line.split()
                if len(parts) == 2 and parts[0] == "oom_kill":
                    kills = int(parts[1])
    except (IOError, OSError, ValueError):
        e.accept()
    if kills <= 0:
        e.accept()
    msg = ("out of memory on %s: the kernel killed %d process(es) of this job "
           "(requested mem=%s)" % (pbs.get_local_nodename(), kills,
                                   _rl(job, "mem")))
    pbs.logjobmsg(jid, "%s: %s" % (e.hook_name, msg))
    path = job.stderr_file() if job.in_ms_mom() else None
    if WRITE_TO_STDERR and path and os.path.isfile(path):
        try:
            with open(path, "a") as fh:
                fh.write("\nPBS: " + msg + "\n")
        except (IOError, OSError):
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
| `EVENTS_TEMPLATE` | `/sys/fs/cgroup/pbs_jobs.service/jobid/{jobid}/memory.events` | Path of memory.events for a job; {jobid} is replaced. Adjust to your cgroup layout. |
| `WRITE_TO_STDERR` | `True` | Also tell the user in the job's stderr file. |

## Install

```
qmgr -c "create hook flag_oom_killed_jobs"
qmgr -c "set hook flag_oom_killed_jobs event = execjob_epilogue"
qmgr -c "import hook flag_oom_killed_jobs application/x-python default flag-oom-killed-jobs.py"
qmgr -c "set hook flag_oom_killed_jobs enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The default path assumes cgroup v2 with the PBS cgroups hook's systemd layout; check where your job cgroups live and that the cgroup still exists when the epilogue runs.
- The hook must be ordered before the cgroups hook's own epilogue cleanup.

{% endraw %}
