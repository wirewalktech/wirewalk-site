---
layout: script
title: "Append a resource usage summary to PBS job output"
seo_title: "Append a resource usage summary to PBS job output"
description: "PBS execjob_epilogue hook that writes requested versus used walltime, CPU time and memory, with CPU efficiency, to the end of the job's stdout file."
summary: "Most users never run qstat -xf on a finished job, so they keep asking for ten times the memory and cores they use. Putting the numbers at the bottom of every output file makes over-requests visible."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: node-setup-cleanup
category_title: "Node setup and cleanup"
kind_label: "PBS execjob_epilogue hook"
code_language: python
filename: "append-usage-summary-to-job-output.py"
download: /assets/pbs-hooks/append-usage-summary-to-job-output.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job efficiency summary", "pbs epilogue print resources used", "pbs job output footer", "pbs memory requested vs used"]
related:
  - { slug: write-job-end-record, title: "Write a JSON record when each PBS job ends" }
  - { slug: flag-oom-killed-jobs, title: "Record when the kernel OOM killer hit a PBS job" }
  - { slug: record-job-energy, title: "Record the CPU energy used by each PBS job" }
  - { slug: rerun-job-on-node-failure, title: "Requeue PBS jobs that exit with infrastructure error codes" }
  - { slug: set-default-job-umask, title: "Set a site umask for PBS job output files" }
---
{% raw %}
## What it does

- Runs only on the job's primary execution host.
- Reads requested and used walltime, CPU time, memory and ncpus from the job.
- Appends a short block to the job's stdout spool file, including CPU efficiency as cput / (walltime x ncpus).

## The script

[Download append-usage-summary-to-job-output.py](/assets/pbs-hooks/append-usage-summary-to-job-output.py){: .download-link} 71 lines, Python 3.

```python
# append-usage-summary-to-job-output.py - Append a resource usage summary to PBS job output
#
# Most users never run qstat -xf on a finished job, so they keep asking for
# ten times the memory and cores they use. Putting the numbers at the bottom
# of every output file makes over-requests visible.
#
# Hook event: execjob_epilogue
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# First line of the appended block.
HEADER = '---- PBS job summary ----'
# Queues whose jobs get no summary.
SKIP_QUEUES = ['interactive']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _ru(job, name):
    try:
        return job.resources_used[name]
    except Exception:
        return None


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if not job.in_ms_mom() or queue in SKIP_QUEUES or job.interactive:
        e.accept()
    path = job.stdout_file()
    if not path or not os.path.isfile(path):
        e.accept()
    wall, cput = _ru(job, "walltime"), _ru(job, "cput")
    ncpus = _ru(job, "ncpus") or _rl(job, "ncpus") or 1
    lines = [HEADER,
             "job id      : %s" % job.id,
             "walltime    : used %s of %s" % (wall, _rl(job, "walltime")),
             "memory      : used %s of %s" % (_ru(job, "mem"), _rl(job, "mem")),
             "cpu time    : %s on %s cores" % (cput, ncpus)]
    if wall and cput is not None and int(wall) > 0:
        eff = 100.0 * int(cput) / (int(wall) * int(ncpus))
        lines.append("cpu use     : %.0f%% of the requested cores" % eff)
    try:
        with open(path, "a") as fh:
            fh.write("\n" + "\n".join(lines) + "\n")
    except (IOError, OSError) as exc:
        pbs.logjobmsg(str(job.id), "%s: cannot write summary: %s" % (e.hook_name, exc))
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
| `HEADER` | `---- PBS job summary ----` | First line of the appended block. |
| `SKIP_QUEUES` | `['interactive']` | Queues whose jobs get no summary. |

## Install

```
qmgr -c "create hook append_usage_summary_to_job_output"
qmgr -c "set hook append_usage_summary_to_job_output event = execjob_epilogue"
qmgr -c "import hook append_usage_summary_to_job_output application/x-python default append-usage-summary-to-job-output.py"
qmgr -c "set hook append_usage_summary_to_job_output enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- job.stdout_file() returns the spool file only when output is spooled on the node; with direct-write output (qsub -k with the d option) check that the path is what you expect.
- resources_used in the epilogue reflects MoM's last poll and can be slightly behind the final accounting record.

{% endraw %}
