---
layout: script
title: "Reject PBS jobs whose output cannot be delivered"
seo_title: "Reject PBS jobs whose output cannot be delivered"
description: "PBS queuejob hook that rejects jobs submitted from, or writing stdout and stderr to, node-local directories such as /tmp that MoM cannot deliver to."
summary: "A job submitted from /tmp on a login node, or with -o pointing there, runs to completion and then loses its output because that path does not exist on the compute node. This hook catches the mistake at submission."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "PBS queuejob hook"
code_language: python
filename: "restrict-output-paths.py"
download: /assets/pbs-hooks/restrict-output-paths.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job output missing", "pbs submit from /tmp", "pbs output_path undeliverable", "pbs stdout lost"]
related:
  - { slug: join-output-by-default, title: "Join PBS stdout and stderr by default" }
  - { slug: sanitize-job-name, title: "Enforce a naming pattern for PBS jobs" }
  - { slug: set-default-job-umask, title: "Set a site umask for PBS job output files" }
  - { slug: restrict-mail-domains, title: "Restrict PBS job mail to approved domains" }
  - { slug: append-usage-summary-to-job-output, title: "Append a resource usage summary to PBS job output" }
---
{% raw %}
## What it does

- Reads PBS_O_WORKDIR from the job's Variable_List and the paths in Output_Path and Error_Path.
- Strips the host: prefix from the output paths.
- Rejects if any of them is under a directory in LOCAL_ONLY_PREFIXES.

## The script

[Download restrict-output-paths.py](/assets/pbs-hooks/restrict-output-paths.py){: .download-link} 55 lines, Python 3.

```python
# restrict-output-paths.py - Reject PBS jobs whose output cannot be delivered
#
# A job submitted from /tmp on a login node, or with -o pointing there, runs
# to completion and then loses its output because that path does not exist on
# the compute node. This hook catches the mistake at submission.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Directories that are not shared between login and compute nodes.
LOCAL_ONLY_PREFIXES = ['/tmp', '/var/tmp', '/dev/shm', '/run']
# Also check the directory qsub was run from.
CHECK_WORKDIR = True
# ------------------------------------------------------------ END CONFIG


def _local(path):
    for prefix in LOCAL_ONLY_PREFIXES:
        if path == prefix or path.startswith(prefix.rstrip("/") + "/"):
            return True
    return False


def main(e):
    job = e.job
    for label, value in (("-o", job.Output_Path), ("-e", job.Error_Path)):
        if not value:
            continue
        path = str(value).split(":", 1)[-1]
        if _local(path):
            e.reject("Output path %s %s is on node-local storage and cannot "
                     "be delivered. Use a shared filesystem." % (label, path))
    env = job.Variable_List
    if CHECK_WORKDIR and env and "PBS_O_WORKDIR" in env:
        workdir = str(env["PBS_O_WORKDIR"])
        if _local(workdir) and not (job.Output_Path and job.Error_Path):
            e.reject("You submitted from %s, which is node-local, so the job's "
                     "output could not be returned. Submit from a shared "
                     "directory or set -o and -e." % workdir)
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
| `LOCAL_ONLY_PREFIXES` | `['/tmp', '/var/tmp', '/dev/shm', '/run']` | Directories that are not shared between login and compute nodes. |
| `CHECK_WORKDIR` | `True` | Also check the directory qsub was run from. |

## Install

```
qmgr -c "create hook restrict_output_paths"
qmgr -c "set hook restrict_output_paths event = queuejob"
qmgr -c "import hook restrict_output_paths application/x-python default restrict-output-paths.py"
qmgr -c "set hook restrict_output_paths enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Interactive jobs have no output files; add an exemption if users legitimately start them from /tmp.

{% endraw %}
