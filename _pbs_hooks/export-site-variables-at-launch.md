---
layout: script
title: "Export site variables into every PBS job"
seo_title: "Export site variables into every PBS job"
description: "PBS execjob_launch hook that adds site-wide environment variables, such as a cluster name and scratch root, to each job without touching user scripts."
summary: "Site paths and cluster names change over time and user scripts hard-code them. This hook injects a small set of variables at launch so scripts can refer to them by name."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS execjob_launch hook"
code_language: python
filename: "export-site-variables-at-launch.py"
download: /assets/pbs-hooks/export-site-variables-at-launch.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs set environment variable for all jobs", "pbs execjob_launch env", "pbs site environment hook", "pbs job environment defaults"]
related:
  - { slug: set-omp-threads-at-launch, title: "Set OMP_NUM_THREADS from the PBS allocation" }
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory on PBS nodes" }
  - { slug: cap-exported-environment-size, title: "Cap the size of the environment passed to PBS jobs" }
  - { slug: join-output-by-default, title: "Join PBS stdout and stderr by default" }
  - { slug: reject-dangerous-env-vars, title: "Reject PBS jobs that export LD_PRELOAD and similar" }
---
{% raw %}
## What it does

- Expands {user}, {jobid} and {host} placeholders in each configured value.
- Adds each variable to the launch environment unless the job already defines it.
- Never touches PBS_ variables.

## The script

[Download export-site-variables-at-launch.py](/assets/pbs-hooks/export-site-variables-at-launch.py){: .download-link} 50 lines, Python 3.

```python
# export-site-variables-at-launch.py - Export site variables into every PBS job
#
# Site paths and cluster names change over time and user scripts hard-code
# them. This hook injects a small set of variables at launch so scripts can
# refer to them by name.
#
# Hook event: execjob_launch
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Variables to export. Placeholders: {user}, {jobid}, {host}.
SITE_VARS = {'SITE_CLUSTER': 'cluster1',
 'SITE_SCRATCH': '/scratch/{user}',
 'SITE_JOB_HOST': '{host}'}
# Overwrite values the job already has.
OVERRIDE = False
# ------------------------------------------------------------ END CONFIG


def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]


def main(e):
    job = e.job
    ctx = {"user": _owner(job), "jobid": str(job.id),
           "host": pbs.get_local_nodename()}
    for name, template in SITE_VARS.items():
        if name.startswith("PBS_"):
            continue
        if OVERRIDE or name not in e.env:
            e.env[name] = template.format(**ctx)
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
| `SITE_VARS` | `{'SITE_CLUSTER': 'cluster1', 'SITE_SCRATCH': '/scratch/{use…` | Variables to export. Placeholders: {user}, {jobid}, {host}. |
| `OVERRIDE` | `False` | Overwrite values the job already has. |

## Install

```
qmgr -c "create hook export_site_variables_at_launch"
qmgr -c "set hook export_site_variables_at_launch event = execjob_launch"
qmgr -c "import hook export_site_variables_at_launch application/x-python default export-site-variables-at-launch.py"
qmgr -c "set hook export_site_variables_at_launch enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
