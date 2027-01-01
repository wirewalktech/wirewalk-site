---
layout: script
title: "Create a per-job scratch directory on PBS nodes"
seo_title: "Create a per-job scratch directory on PBS nodes"
description: "PBS execjob_begin and execjob_launch hook that creates a private scratch directory for each job on every node and exports its path to the job."
summary: "Jobs that share one scratch directory overwrite each other's files and leave debris nobody owns. A directory per job, owned by the job's user, keeps runs apart and makes cleanup a single delete."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: node-setup-cleanup
category_title: "Node setup and cleanup"
kind_label: "PBS execjob_begin and execjob_launch hook"
code_language: python
filename: "create-job-scratch-dir.py"
download: /assets/pbs-hooks/create-job-scratch-dir.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs per job scratch directory", "pbs prologue mkdir scratch", "pbs local scratch hook", "pbs tmpdir per job"]
related:
  - { slug: remove-job-scratch-dir, title: "Remove the per-job scratch directory when a PBS job ends" }
  - { slug: publish-scratch-free-space, title: "Publish free local scratch space as a PBS resource" }
  - { slug: clean-old-scratch-at-startup, title: "Remove stale scratch directories when PBS MoM starts" }
  - { slug: kill-stray-user-processes, title: "Kill processes a PBS job left behind on the node" }
  - { slug: require-select-syntax, title: "Reject old nodes= and ncpus= PBS requests" }
---
{% raw %}
## What it does

- At job begin on each node, creates SCRATCH_ROOT/<jobid> with mode 0700 and gives it to the job's user.
- Rejects the job start and requeues the job if the directory cannot be created.
- At launch, sets the variable named in ENV_NAME to that path in the job's environment.

## The script

[Download create-job-scratch-dir.py](/assets/pbs-hooks/create-job-scratch-dir.py){: .download-link} 62 lines, Python 3.

```python
# create-job-scratch-dir.py - Create a per-job scratch directory on PBS nodes
#
# Jobs that share one scratch directory overwrite each other's files and leave
# debris nobody owns. A directory per job, owned by the job's user, keeps runs
# apart and makes cleanup a single delete.
#
# Hook event: execjob_begin,execjob_launch
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pwd
import pbs

# ---------------------------------------------------------------- CONFIG
# Node-local directory that holds per-job directories.
SCRATCH_ROOT = '/local/scratch'
# Environment variable that carries the path.
ENV_NAME = 'JOB_SCRATCH'
# Change ownership to the job's user (needs root; set False only for testing).
CHOWN = True
# ------------------------------------------------------------ END CONFIG


def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]


def main(e):
    job = e.job
    path = os.path.join(SCRATCH_ROOT, str(job.id))
    if e.type == pbs.EXECJOB_LAUNCH:
        if os.path.isdir(path):
            e.env[ENV_NAME] = path
        e.accept()
    try:
        if not os.path.isdir(path):
            os.mkdir(path, 0o700)
        if CHOWN:
            pw = pwd.getpwnam(_owner(job))
            os.chown(path, pw.pw_uid, pw.pw_gid)
    except (OSError, KeyError) as exc:
        pbs.logjobmsg(str(job.id), "%s: cannot create %s: %s"
                      % (e.hook_name, path, exc))
        job.rerun()
        e.reject("cannot create job scratch directory on %s"
                 % pbs.get_local_nodename())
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
| `SCRATCH_ROOT` | `/local/scratch` | Node-local directory that holds per-job directories. |
| `ENV_NAME` | `JOB_SCRATCH` | Environment variable that carries the path. |
| `CHOWN` | `True` | Change ownership to the job's user (needs root; set False only for testing). |

## Install

```
qmgr -c "create hook create_job_scratch_dir"
qmgr -c "set hook create_job_scratch_dir event = \"execjob_begin,execjob_launch\""
qmgr -c "import hook create_job_scratch_dir application/x-python default create-job-scratch-dir.py"
qmgr -c "set hook create_job_scratch_dir enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- PBS can already give each job a private TMPDIR under $tmpdir in the MoM config; use this hook when you need a different location, name or lifetime.

{% endraw %}
