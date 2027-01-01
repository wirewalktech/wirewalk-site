---
layout: script
title: "Restrict PBS container jobs to approved registries"
seo_title: "Restrict PBS container jobs to approved registries"
description: "PBS queuejob hook that checks the container image a job names in its environment against approved registries and blocks privileged runtime options."
summary: "Container jobs that pull arbitrary images from the internet, or pass options such as --privileged, bypass the controls on the rest of the software stack. This hook accepts only images from registries and paths you list."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: containers
category_title: "Containers"
kind_label: "PBS queuejob hook"
code_language: python
filename: "validate-container-image.py"
download: /assets/pbs-hooks/validate-container-image.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs container image policy", "pbs apptainer registry allowlist", "pbs singularity jobs restrict", "pbs block privileged containers"]
related:
  - { slug: check-container-image-on-node, title: "Check the container image exists before a PBS job starts" }
  - { slug: remove-leftover-containers, title: "Remove containers a PBS job left running" }
  - { slug: reject-dangerous-env-vars, title: "Reject PBS jobs that export LD_PRELOAD and similar" }
  - { slug: restrict-mail-domains, title: "Restrict PBS job mail to approved domains" }
---
{% raw %}
## What it does

- Reads the image reference from the job variable named in IMAGE_VAR.
- Accepts local image files under ALLOWED_PATH_PREFIXES and registry references that start with an entry in ALLOWED_REGISTRIES.
- Rejects other images, and any blocked option found in the variable named in OPTIONS_VAR.

## The script

[Download validate-container-image.py](/assets/pbs-hooks/validate-container-image.py){: .download-link} 63 lines, Python 3.

```python
# validate-container-image.py - Restrict PBS container jobs to approved registries
#
# Container jobs that pull arbitrary images from the internet, or pass options
# such as --privileged, bypass the controls on the rest of the software stack.
# This hook accepts only images from registries and paths you list.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Job environment variable that names the image (qsub -v CONTAINER_IMAGE=...).
IMAGE_VAR = 'CONTAINER_IMAGE'
# Job environment variable with extra runtime options.
OPTIONS_VAR = 'CONTAINER_OPTS'
# Accepted registry prefixes.
ALLOWED_REGISTRIES = ['registry.example.org/', 'docker://registry.example.org/']
# Accepted directories for image files.
ALLOWED_PATH_PREFIXES = ['/apps/containers/', '/project/']
# Runtime options users may not pass.
BLOCKED_OPTIONS = ['--privileged',
 '--cap-add',
 '--device',
 '--pid=host',
 '--net=host',
 '--fakeroot']
# ------------------------------------------------------------ END CONFIG


def main(e):
    env = e.job.Variable_List
    if not env or IMAGE_VAR not in env or not str(env[IMAGE_VAR]):
        e.accept()  # not a container job
    image = str(env[IMAGE_VAR])
    if image.startswith("/"):
        ok = ".." not in image.split("/") and \
            any(image.startswith(p) for p in ALLOWED_PATH_PREFIXES)
    else:
        ok = any(image.startswith(r) for r in ALLOWED_REGISTRIES)
    if not ok:
        e.reject("Container image '%s' is not from an approved location. "
                 "Allowed: %s" % (image, ", ".join(ALLOWED_REGISTRIES +
                                                    ALLOWED_PATH_PREFIXES)))
    opts = str(env[OPTIONS_VAR]) if OPTIONS_VAR in env else ""
    for word in opts.split():
        for blocked in BLOCKED_OPTIONS:
            if word == blocked or word.startswith(blocked + "=") or \
                    word.startswith(blocked):
                e.reject("Container option '%s' is not allowed." % word)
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
| `IMAGE_VAR` | `CONTAINER_IMAGE` | Job environment variable that names the image (qsub -v CONTAINER_IMAGE=...). |
| `OPTIONS_VAR` | `CONTAINER_OPTS` | Job environment variable with extra runtime options. |
| `ALLOWED_REGISTRIES` | `['registry.example.org/', 'docker://registry.example.org/']` | Accepted registry prefixes. |
| `ALLOWED_PATH_PREFIXES` | `['/apps/containers/', '/project/']` | Accepted directories for image files. |
| `BLOCKED_OPTIONS` | `['--privileged', '--cap-add', '--device', '--pid=host', '--…` | Runtime options users may not pass. |

## Install

```
qmgr -c "create hook validate_container_image"
qmgr -c "set hook validate_container_image event = queuejob"
qmgr -c "import hook validate_container_image application/x-python default validate-container-image.py"
qmgr -c "set hook validate_container_image enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 5 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The variable names are a site convention shared with whatever launches the container (a wrapper script or the PBS container hook). A user who runs the container runtime directly in the job script is not covered.
- PBS stores commas in variable values escaped; image references with commas may not compare as written.

{% endraw %}
