---
layout: script
title: "Remove the per-job scratch directory when a PBS job ends"
seo_title: "Remove the per-job scratch directory when a PBS job ends"
description: "PBS execjob_end hook that deletes the job's private scratch directory on every node after the job finishes, with guards against deleting the wrong path."
summary: "Local scratch fills up within days if job directories are not removed, and the next job then fails with no space. This hook removes each job's directory as the job leaves the node."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: node-setup-cleanup
category_title: "Node setup and cleanup"
kind_label: "PBS execjob_end hook"
code_language: python
filename: "remove-job-scratch-dir.py"
download: /assets/pbs-hooks/remove-job-scratch-dir.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs epilogue clean scratch", "pbs delete job scratch", "pbs local disk full after jobs", "pbs execjob_end hook cleanup"]
related:
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory on PBS nodes" }
  - { slug: clean-user-files-in-tmp, title: "Clean a user's /tmp and /dev/shm files after PBS jobs" }
  - { slug: clean-old-scratch-at-startup, title: "Remove stale scratch directories when PBS MoM starts" }
  - { slug: kill-stray-user-processes, title: "Kill processes a PBS job left behind on the node" }
  - { slug: publish-scratch-free-space, title: "Publish free local scratch space as a PBS resource" }
---
{% raw %}
## What it does

- Builds the path SCRATCH_ROOT/<jobid> for the ending job.
- Refuses to act unless the path is a real directory directly under SCRATCH_ROOT and not a symbolic link.
- Removes the tree and logs failures against the job without blocking job end.

## The script

[Download remove-job-scratch-dir.py](/assets/pbs-hooks/remove-job-scratch-dir.py){: .download-link} 51 lines, Python 3.

```python
# remove-job-scratch-dir.py - Remove the per-job scratch directory when a PBS job ends
#
# Local scratch fills up within days if job directories are not removed, and
# the next job then fails with no space. This hook removes each job's
# directory as the job leaves the node.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import shutil
import pbs

# ---------------------------------------------------------------- CONFIG
# Node-local directory that holds per-job directories.
SCRATCH_ROOT = '/local/scratch'
# Keep the directory when the job exited non-zero, for debugging.
KEEP_ON_FAILURE = False
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    jid = str(job.id)
    path = os.path.join(SCRATCH_ROOT, jid)
    safe = (jid and "/" not in jid and jid not in (".", "..") and
            os.path.isdir(path) and not os.path.islink(path) and
            os.path.dirname(os.path.realpath(path)) == os.path.realpath(SCRATCH_ROOT))
    if not safe:
        e.accept()
    if KEEP_ON_FAILURE and job.Exit_status not in (None, 0):
        pbs.logjobmsg(jid, "%s: keeping %s (exit status %s)"
                      % (e.hook_name, path, job.Exit_status))
        e.accept()
    try:
        shutil.rmtree(path)
    except OSError as exc:
        pbs.logjobmsg(jid, "%s: could not remove %s: %s" % (e.hook_name, path, exc))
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
| `KEEP_ON_FAILURE` | `False` | Keep the directory when the job exited non-zero, for debugging. |

## Install

```
qmgr -c "create hook remove_job_scratch_dir"
qmgr -c "set hook remove_job_scratch_dir event = execjob_end"
qmgr -c "set hook remove_job_scratch_dir alarm = 300"
qmgr -c "import hook remove_job_scratch_dir application/x-python default remove-job-scratch-dir.py"
qmgr -c "set hook remove_job_scratch_dir enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Deleting millions of small files can take longer than the default hook alarm; the install line raises it to 300 seconds.

{% endraw %}
