---
layout: script
title: "Set OMP_NUM_THREADS from the PBS allocation"
seo_title: "Set OMP_NUM_THREADS from the PBS allocation"
description: "PBS execjob_launch hook that sets OMP_NUM_THREADS and related thread-count variables to the cores assigned on the host when the job did not set them."
summary: "OpenMP and BLAS libraries default to one thread per core on the whole node, so a 4-core job on a 128-core node starts 128 threads. This hook sets the thread count to the cores the job was actually given on that host."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS execjob_launch hook"
code_language: python
filename: "set-omp-threads-at-launch.py"
download: /assets/pbs-hooks/set-omp-threads-at-launch.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs omp_num_threads", "pbs job too many threads", "pbs execjob_launch environment", "pbs mkl threads oversubscribe"]
related:
  - { slug: export-site-variables-at-launch, title: "Export site variables into every PBS job" }
  - { slug: cap-exported-environment-size, title: "Cap the size of the environment passed to PBS jobs" }
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory on PBS nodes" }
  - { slug: join-output-by-default, title: "Join PBS stdout and stderr by default" }
  - { slug: check-allocation-balance, title: "Reject PBS jobs that exceed the project's allocation" }
---
{% raw %}
## What it does

- Reads the ncpus assigned on the local vnodes from the event's vnode list.
- For each variable in THREAD_VARS that the job has not set, writes the core count into the launch environment.
- Leaves the environment alone if the count cannot be determined.

## The script

[Download set-omp-threads-at-launch.py](/assets/pbs-hooks/set-omp-threads-at-launch.py){: .download-link} 46 lines, Python 3.

```python
# set-omp-threads-at-launch.py - Set OMP_NUM_THREADS from the PBS allocation
#
# OpenMP and BLAS libraries default to one thread per core on the whole node,
# so a 4-core job on a 128-core node starts 128 threads. This hook sets the
# thread count to the cores the job was actually given on that host.
#
# Hook event: execjob_launch
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Environment variables to set.
THREAD_VARS = ['OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS']
# Overwrite values the user already set.
OVERRIDE = False
# ------------------------------------------------------------ END CONFIG


def main(e):
    ncpus = 0
    for name in e.vnode_list.keys():
        try:
            val = e.vnode_list[name].resources_available["ncpus"]
        except Exception:
            val = None
        if val:
            ncpus += int(val)
    if ncpus <= 0:
        e.accept()
    for var in THREAD_VARS:
        if OVERRIDE or var not in e.env:
            e.env[var] = str(ncpus)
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
| `THREAD_VARS` | `['OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREAD…` | Environment variables to set. |
| `OVERRIDE` | `False` | Overwrite values the user already set. |

## Install

```
qmgr -c "create hook set_omp_threads_at_launch"
qmgr -c "set hook set_omp_threads_at_launch event = execjob_launch"
qmgr -c "import hook set_omp_threads_at_launch application/x-python default set-omp-threads-at-launch.py"
qmgr -c "set hook set_omp_threads_at_launch enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- In execjob_launch the vnode list describes what is assigned to the job on this host; confirm on your version that resources_available.ncpus there is the job's share and not the node total.
- PBS already sets NCPUS and OMP_NUM_THREADS for many job types; check what your version does before adding this hook.

{% endraw %}
