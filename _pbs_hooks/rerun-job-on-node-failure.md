---
layout: script
title: "Requeue PBS jobs that exit with infrastructure error codes"
seo_title: "Requeue PBS jobs that exit with infrastructure error codes"
description: "PBS execjob_epilogue hook that requeues a job when its exit status is one of a list of codes reserved for node or filesystem faults, up to a retry limit."
summary: "When a job dies because the node lost a mount or a GPU, the user should not have to notice and resubmit. If your wrappers exit with agreed codes for such faults, this hook puts the job back in the queue."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: node-setup-cleanup
category_title: "Node setup and cleanup"
kind_label: "PBS execjob_epilogue hook"
code_language: python
filename: "rerun-job-on-node-failure.py"
download: /assets/pbs-hooks/rerun-job-on-node-failure.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs requeue job on failure", "pbs job.rerun epilogue", "pbs automatic resubmit", "pbs exit code requeue"]
related:
  - { slug: check-filesystems-before-job, title: "Check required filesystems before a PBS job starts" }
  - { slug: tolerate-node-failures-for-large-jobs, title: "Let large PBS jobs tolerate node failures at start" }
  - { slug: require-rerunnable-in-preempt-queue, title: "Require rerunnable jobs in a preemptible PBS queue" }
  - { slug: snapshot-processes-before-kill, title: "Save a process snapshot before PBS kills a job" }
---
{% raw %}
## What it does

- Runs on the primary execution host and reads the job's exit status.
- If the status is in RERUN_EXIT_CODES and the job has run fewer than MAX_RUNS times, flags it for rerun.
- Logs the decision against the job; jobs marked not rerunnable are left alone.

## The script

[Download rerun-job-on-node-failure.py](/assets/pbs-hooks/rerun-job-on-node-failure.py){: .download-link} 50 lines, Python 3.

```python
# rerun-job-on-node-failure.py - Requeue PBS jobs that exit with infrastructure error codes
#
# When a job dies because the node lost a mount or a GPU, the user should not
# have to notice and resubmit. If your wrappers exit with agreed codes for
# such faults, this hook puts the job back in the queue.
#
# Hook event: execjob_epilogue
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Exit codes that mean 'infrastructure problem, try again' at your site.
RERUN_EXIT_CODES = [75, 99]
# Give up after the job has run this many times.
MAX_RUNS = 3
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    if not job.in_ms_mom() or job.Exit_status is None:
        e.accept()
    status = int(job.Exit_status)
    if status not in RERUN_EXIT_CODES:
        e.accept()
    rerunable = job.Rerunable
    if rerunable is not None and str(rerunable) in ("0", "False", "false", "n"):
        e.accept()
    runs = int(job.run_count or 1)
    if runs >= MAX_RUNS:
        pbs.logjobmsg(str(job.id), "%s: exit %d after %d runs, not requeueing"
                      % (e.hook_name, status, runs))
        e.accept()
    pbs.logjobmsg(str(job.id), "%s: exit %d, requeueing (run %d of %d)"
                  % (e.hook_name, status, runs, MAX_RUNS))
    job.rerun()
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
| `RERUN_EXIT_CODES` | `[75, 99]` | Exit codes that mean 'infrastructure problem, try again' at your site. |
| `MAX_RUNS` | `3` | Give up after the job has run this many times. |

## Install

```
qmgr -c "create hook rerun_job_on_node_failure"
qmgr -c "set hook rerun_job_on_node_failure event = execjob_epilogue"
qmgr -c "import hook rerun_job_on_node_failure application/x-python default rerun-job-on-node-failure.py"
qmgr -c "set hook rerun_job_on_node_failure enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The exit codes are a site convention. Nothing in PBS sets 75 or 99; your job wrappers or applications must.
- A requeued job may land on the same bad node unless a health check has taken it offline.

{% endraw %}
