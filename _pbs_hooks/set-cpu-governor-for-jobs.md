---
layout: script
title: "Switch the CPU governor when PBS jobs start and end"
seo_title: "Switch the CPU governor when PBS jobs start and end"
description: "PBS execjob_begin and execjob_end hook that sets the cpufreq governor to performance while a whole-node job runs and back to a power-saving one after."
summary: "Idle nodes waste power under the performance governor, and busy nodes lose speed under a power-saving one. Tying the governor to job start and end gives full speed for jobs and lower draw in between."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: energy-power
category_title: "Energy and power"
kind_label: "PBS execjob_begin and execjob_end hook"
code_language: python
filename: "set-cpu-governor-for-jobs.py"
download: /assets/pbs-hooks/set-cpu-governor-for-jobs.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs cpu governor", "pbs power saving idle nodes", "pbs cpufreq hook", "pbs performance governor jobs"]
related:
  - { slug: record-job-energy, title: "Record the CPU energy used by each PBS job" }
  - { slug: publish-node-power-draw, title: "Publish each PBS node's power draw as a resource" }
  - { slug: drop-page-cache-after-job, title: "Drop the page cache after whole-node PBS jobs" }
  - { slug: guard-cluster-power-cap, title: "Delay large PBS jobs while the cluster is near its power cap" }
  - { slug: tolerate-node-failures-for-large-jobs, title: "Let large PBS jobs tolerate node failures at start" }
---
{% raw %}
## What it does

- Acts only for queues in WHOLE_NODE_QUEUES, where one job owns the node.
- At job begin writes BUSY_GOVERNOR to every CPU's scaling_governor file.
- At job end writes IDLE_GOVERNOR back.

## The script

[Download set-cpu-governor-for-jobs.py](/assets/pbs-hooks/set-cpu-governor-for-jobs.py){: .download-link} 53 lines, Python 3.

```python
# set-cpu-governor-for-jobs.py - Switch the CPU governor when PBS jobs start and end
#
# Idle nodes waste power under the performance governor, and busy nodes lose
# speed under a power-saving one. Tying the governor to job start and end
# gives full speed for jobs and lower draw in between.
#
# Hook event: execjob_begin,execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import glob
import pbs

# ---------------------------------------------------------------- CONFIG
# Queues whose jobs have the node to themselves.
WHOLE_NODE_QUEUES = ['wholenode', 'mpi']
# Governor while a job runs.
BUSY_GOVERNOR = 'performance'
# Governor when the node is idle.
IDLE_GOVERNOR = 'powersave'
# sysfs files to write.
GOVERNOR_GLOB = '/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor'
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue not in WHOLE_NODE_QUEUES:
        e.accept()
    governor = BUSY_GOVERNOR if e.type == pbs.EXECJOB_BEGIN else IDLE_GOVERNOR
    failed = 0
    for path in glob.glob(GOVERNOR_GLOB):
        try:
            with open(path, "w") as fh:
                fh.write(governor)
        except (IOError, OSError):
            failed += 1
    if failed:
        pbs.logmsg(pbs.LOG_WARNING, "%s: could not set governor on %d CPUs"
                   % (e.hook_name, failed))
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
| `WHOLE_NODE_QUEUES` | `['wholenode', 'mpi']` | Queues whose jobs have the node to themselves. |
| `BUSY_GOVERNOR` | `performance` | Governor while a job runs. |
| `IDLE_GOVERNOR` | `powersave` | Governor when the node is idle. |
| `GOVERNOR_GLOB` | `/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor` | sysfs files to write. |

## Install

```
qmgr -c "create hook set_cpu_governor_for_jobs"
qmgr -c "set hook set_cpu_governor_for_jobs event = \"execjob_begin,execjob_end\""
qmgr -c "import hook set_cpu_governor_for_jobs application/x-python default set-cpu-governor-for-jobs.py"
qmgr -c "set hook set_cpu_governor_for_jobs enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Available governor names depend on the cpufreq driver: intel_pstate offers performance and powersave only.
- On shared nodes one job's end would slow its neighbours, so the hook is limited to whole-node queues.

{% endraw %}
