---
layout: script
title: "Restrict the shells PBS jobs may request"
seo_title: "Restrict the shells PBS jobs may request"
description: "PBS queuejob hook that rejects qsub -S values outside a list of installed shells, so jobs do not fail at start with an unhelpful exec error."
summary: "A -S path that exists on the user's laptop or on the login node but not on the compute nodes makes the job die at start with no output. This hook checks the requested shell against what the compute image provides."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "PBS queuejob hook"
code_language: python
filename: "restrict-job-shell.py"
download: /assets/pbs-hooks/restrict-job-shell.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qsub -S shell", "pbs job fails to start shell", "pbs shell_path_list", "pbs allowed shells"]
related:
  - { slug: sanitize-job-name, title: "Enforce a naming pattern for PBS jobs" }
  - { slug: reject-dangerous-env-vars, title: "Reject PBS jobs that export LD_PRELOAD and similar" }
  - { slug: restrict-output-paths, title: "Reject PBS jobs whose output cannot be delivered" }
  - { slug: restrict-mail-domains, title: "Restrict PBS job mail to approved domains" }
  - { slug: require-memory-request, title: "Require a memory request on every PBS job" }
---
{% raw %}
## What it does

- Reads Shell_Path_List and splits it into path[@host] entries.
- Compares each path with ALLOWED_SHELLS.
- Rejects the job on the first path that is not listed.

## The script

[Download restrict-job-shell.py](/assets/pbs-hooks/restrict-job-shell.py){: .download-link} 44 lines, Python 3.

```python
# restrict-job-shell.py - Restrict the shells PBS jobs may request
#
# A -S path that exists on the user's laptop or on the login node but not on
# the compute nodes makes the job die at start with no output. This hook
# checks the requested shell against what the compute image provides.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Interpreters present on the compute nodes.
ALLOWED_SHELLS = ['/bin/bash',
 '/bin/sh',
 '/bin/tcsh',
 '/bin/zsh',
 '/usr/bin/bash',
 '/usr/bin/python3']
# ------------------------------------------------------------ END CONFIG


def main(e):
    shells = e.job.Shell_Path_List
    if not shells:
        e.accept()
    for entry in str(shells).split(","):
        path = entry.split("@", 1)[0].strip()
        if path and path not in ALLOWED_SHELLS:
            e.reject("Shell '%s' (qsub -S) is not available on the compute "
                     "nodes. Allowed: %s" % (path, ", ".join(ALLOWED_SHELLS)))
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
| `ALLOWED_SHELLS` | `['/bin/bash', '/bin/sh', '/bin/tcsh', '/bin/zsh', '/usr/bin…` | Interpreters present on the compute nodes. |

## Install

```
qmgr -c "create hook restrict_job_shell"
qmgr -c "set hook restrict_job_shell event = queuejob"
qmgr -c "import hook restrict_job_shell application/x-python default restrict-job-shell.py"
qmgr -c "set hook restrict_job_shell enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
