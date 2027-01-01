---
layout: script
title: "Add missing license requests to PBS jobs"
seo_title: "Add missing license requests to PBS jobs"
description: "PBS queuejob hook that maps the software a job declares to a license resource and adds or requires that resource, so licensed jobs wait for a free seat."
summary: "A job that starts without a license seat sits idle on its nodes or fails after queueing for hours. If jobs request the license as a resource, the scheduler only starts them when a seat is free."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: licenses
category_title: "Licenses"
kind_label: "PBS queuejob hook"
code_language: python
filename: "require-license-request.py"
download: /assets/pbs-hooks/require-license-request.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs license resource", "pbs flexlm job request", "pbs -l software", "pbs job fails no license"]
related:
  - { slug: license-count-for-server-dyn-res, title: "Report free FlexLM licenses to the PBS scheduler" }
  - { slug: require-account-string, title: "Require an account string on every PBS job" }
  - { slug: default-mem-per-cpu, title: "Fill in PBS memory from cores when none is requested" }
  - { slug: cap-memory-per-cpu, title: "Cap memory per CPU in PBS job requests" }
---
{% raw %}
## What it does

- Reads the job's software resource (qsub -l software=name).
- Looks the name up in LICENSE_MAP to find the license resource and the seats per job.
- Adds the license resource to the job if it is missing, or rejects when AUTO_ADD is False.

## The script

[Download require-license-request.py](/assets/pbs-hooks/require-license-request.py){: .download-link} 53 lines, Python 3.

```python
# require-license-request.py - Add missing license requests to PBS jobs
#
# A job that starts without a license seat sits idle on its nodes or fails
# after queueing for hours. If jobs request the license as a resource, the
# scheduler only starts them when a seat is free.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): lic_solver
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Map of software name to [license resource, seats per job].
LICENSE_MAP = {'solver': ['lic_solver', 1]}
# Add the license request automatically instead of rejecting.
AUTO_ADD = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def main(e):
    job = e.job
    software = _rl(job, "software")
    if not software or str(software) not in LICENSE_MAP:
        e.accept()
    resource, seats = LICENSE_MAP[str(software)]
    if _rl(job, resource):
        e.accept()
    if not AUTO_ADD:
        e.reject("Jobs using %s must request a license: add -l %s=%d"
                 % (software, resource, seats))
    job.Resource_List[resource] = seats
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
| `LICENSE_MAP` | `{'solver': ['lic_solver', 1]}` | Map of software name to [license resource, seats per job]. |
| `AUTO_ADD` | `True` | Add the license request automatically instead of rejecting. |

## Install

```
# once, if the custom resource does not exist yet:
qmgr -c "create resource lic_solver type=long"
qmgr -c "create hook require_license_request"
qmgr -c "set hook require_license_request event = queuejob"
qmgr -c "import hook require_license_request application/x-python default require-license-request.py"
qmgr -c "set hook require_license_request enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The license resource must be a server-level consumable that the scheduler knows (listed on the resources: line of sched_config) and is fed by server_dyn_res or a static count.
- It relies on users declaring -l software=; jobs that do not are not caught.

{% endraw %}
