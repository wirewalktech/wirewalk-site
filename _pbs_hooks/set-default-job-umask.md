---
layout: script
title: "Set a site umask for PBS job output files"
seo_title: "Set a site umask for PBS job output files"
description: "PBS queuejob hook that gives jobs a site umask such as 027 when the user set none, so project groups can read job output, and blocks world-writable."
summary: "MoM creates a job's stdout and stderr with umask 077 unless the job carries a umask attribute, so teammates cannot read each other's output. This hook applies a site default and refuses values that allow world write."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS queuejob hook"
code_language: python
filename: "set-default-job-umask.py"
download: /assets/pbs-hooks/set-default-job-umask.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job umask", "pbs output file permissions", "pbs -W umask", "pbs job output group readable"]
related:
  - { slug: restrict-output-paths, title: "Reject PBS jobs whose output cannot be delivered" }
  - { slug: join-output-by-default, title: "Join PBS stdout and stderr by default" }
  - { slug: set-sandbox-private-by-queue, title: "Run PBS jobs in a private sandbox per queue" }
  - { slug: default-walltime-by-queue, title: "Set a default PBS walltime per queue" }
  - { slug: clean-user-files-in-tmp, title: "Clean a user's /tmp and /dev/shm files after PBS jobs" }
---
{% raw %}
## What it does

- Checks whether the job already carries a umask attribute.
- If not, sets it to DEFAULT_UMASK.
- Rejects user-supplied umasks that leave files world-writable when BLOCK_WORLD_WRITABLE is True.

## The script

[Download set-default-job-umask.py](/assets/pbs-hooks/set-default-job-umask.py){: .download-link} 42 lines, Python 3.

```python
# set-default-job-umask.py - Set a site umask for PBS job output files
#
# MoM creates a job's stdout and stderr with umask 077 unless the job carries
# a umask attribute, so teammates cannot read each other's output. This hook
# applies a site default and refuses values that allow world write.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# umask applied to job output files when none is given, as octal digits.
DEFAULT_UMASK = '027'
# Reject -W umask values that allow world write.
BLOCK_WORLD_WRITABLE = True
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    if job.umask is None or str(job.umask) == "":
        # PBS keeps the digits as a decimal number and MoM reads them back as
        # octal, so 027 is stored as 27.
        job.umask = int(DEFAULT_UMASK)
        e.accept()
    digits = str(job.umask).zfill(3)
    if BLOCK_WORLD_WRITABLE and not int(digits[-1]) & 2:
        e.reject("umask %s would create world-writable output files." % digits)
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
| `DEFAULT_UMASK` | `027` | umask applied to job output files when none is given, as octal digits. |
| `BLOCK_WORLD_WRITABLE` | `True` | Reject -W umask values that allow world write. |

## Install

```
qmgr -c "create hook set_default_job_umask"
qmgr -c "set hook set_default_job_umask event = queuejob"
qmgr -c "import hook set_default_job_umask application/x-python default set-default-job-umask.py"
qmgr -c "set hook set_default_job_umask enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The digits-as-decimal storage was read from resmom/start_exec.c; confirm with qsub -W umask=022 and qstat -f on your version.

{% endraw %}
