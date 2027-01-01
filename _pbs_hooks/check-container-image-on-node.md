---
layout: script
title: "Check the container image exists before a PBS job starts"
seo_title: "Check the container image exists before a PBS job starts"
description: "PBS execjob_begin hook that verifies the image file a container job names is readable on the execution host and deletes the job with a clear reason if not."
summary: "A container job whose image path has a typo, or sits on a filesystem the compute nodes do not mount, waits in the queue and then fails in its first second with an obscure runtime error. This hook checks the file first and explains."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: containers
category_title: "Containers"
kind_label: "PBS execjob_begin hook"
code_language: python
filename: "check-container-image-on-node.py"
download: /assets/pbs-hooks/check-container-image-on-node.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs container job image not found", "pbs apptainer sif missing", "pbs execjob_begin delete job", "pbs singularity job fails immediately"]
related:
  - { slug: validate-container-image, title: "Restrict PBS container jobs to approved registries" }
  - { slug: remove-leftover-containers, title: "Remove containers a PBS job left running" }
  - { slug: check-filesystems-before-job, title: "Check required filesystems before a PBS job starts" }
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
---
{% raw %}
## What it does

- Reads the image path from the job variable named in IMAGE_VAR; registry references are skipped.
- Checks on the primary execution host that the path is a readable regular file of at least MIN_BYTES.
- If not, logs the reason against the job, deletes the job and rejects the start.

## The script

[Download check-container-image-on-node.py](/assets/pbs-hooks/check-container-image-on-node.py){: .download-link} 54 lines, Python 3.

```python
# check-container-image-on-node.py - Check the container image exists before a PBS job starts
#
# A container job whose image path has a typo, or sits on a filesystem the
# compute nodes do not mount, waits in the queue and then fails in its first
# second with an obscure runtime error. This hook checks the file first and
# explains.
#
# Hook event: execjob_begin
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Job environment variable that names the image.
IMAGE_VAR = 'CONTAINER_IMAGE'
# Smaller files are treated as truncated images.
MIN_BYTES = 1024
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    env = job.Variable_List
    if not job.in_ms_mom() or not env or IMAGE_VAR not in env:
        e.accept()
    image = str(env[IMAGE_VAR])
    if not image.startswith("/"):
        e.accept()  # pulled from a registry at run time
    reason = None
    if not os.path.isfile(image):
        reason = "does not exist on %s" % pbs.get_local_nodename()
    elif not os.access(image, os.R_OK):
        reason = "is not readable"
    elif os.path.getsize(image) < MIN_BYTES:
        reason = "is only %d bytes" % os.path.getsize(image)
    if reason is None:
        e.accept()
    pbs.logjobmsg(str(job.id), "%s: container image %s %s; deleting job"
                  % (e.hook_name, image, reason))
    job.delete()
    e.reject("container image %s %s" % (image, reason))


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
| `IMAGE_VAR` | `CONTAINER_IMAGE` | Job environment variable that names the image. |
| `MIN_BYTES` | `1024` | Smaller files are treated as truncated images. |

## Install

```
qmgr -c "create hook check_container_image_on_node"
qmgr -c "set hook check_container_image_on_node event = execjob_begin"
qmgr -c "import hook check_container_image_on_node application/x-python default check-container-image-on-node.py"
qmgr -c "set hook check_container_image_on_node enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The check runs as root, so a file the user cannot read still passes; the runtime then reports the permission error.
- Deleting the job is deliberate: requeueing would repeat the failure. The user sees the reason in the job's server log entry (tracejob), not in the output file.

{% endraw %}
