---
layout: script
title: "Remove containers a PBS job left running"
seo_title: "Remove containers a PBS job left running"
description: "PBS execjob_end hook that lists containers labeled with the ended job's ID through the container CLI and force-removes them from the node."
summary: "Containers started through a daemon-based runtime are children of the daemon, not of the job, so they keep running after PBS has cleaned up the job's own processes. This hook removes them by label."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: containers
category_title: "Containers"
kind_label: "PBS execjob_end hook"
code_language: python
filename: "remove-leftover-containers.py"
download: /assets/pbs-hooks/remove-leftover-containers.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs docker container cleanup", "pbs podman leftover containers", "pbs epilogue remove containers", "pbs container still running after job"]
related:
  - { slug: validate-container-image, title: "Restrict PBS container jobs to approved registries" }
  - { slug: check-container-image-on-node, title: "Check the container image exists before a PBS job starts" }
  - { slug: kill-stray-user-processes, title: "Kill processes a PBS job left behind on the node" }
  - { slug: block-system-users, title: "Block root and system accounts from running PBS jobs" }
---
{% raw %}
## What it does

- Runs the container CLI to list container IDs whose label matches the job ID.
- Force-removes each container found.
- Logs the count against the job; does nothing on nodes without the runtime.

## The script

[Download remove-leftover-containers.py](/assets/pbs-hooks/remove-leftover-containers.py){: .download-link} 56 lines, Python 3.

```python
# remove-leftover-containers.py - Remove containers a PBS job left running
#
# Containers started through a daemon-based runtime are children of the
# daemon, not of the job, so they keep running after PBS has cleaned up the
# job's own processes. This hook removes them by label.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import pbs

# ---------------------------------------------------------------- CONFIG
# Container CLI: docker or podman.
RUNTIME = '/usr/bin/docker'
# Label your launch wrapper puts on containers, with the job ID as value.
LABEL = 'pbs_jobid'
# ------------------------------------------------------------ END CONFIG


def _run(cmd, timeout=20):
    """Run a command, return (exit_code, stdout). Never raises."""
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout,
                           universal_newlines=True)
        return p.returncode, p.stdout
    except Exception as exc:
        return 127, str(exc)


def main(e):
    jid = str(e.job.id)
    rc, out = _run([RUNTIME, "ps", "-a", "-q", "--filter",
                    "label=%s=%s" % (LABEL, jid)], 30)
    if rc != 0:
        e.accept()
    ids = out.split()
    for cid in ids:
        _run([RUNTIME, "rm", "-f", cid], 30)
    if ids:
        pbs.logjobmsg(jid, "%s: removed %d leftover container(s)"
                      % (e.hook_name, len(ids)))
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
| `RUNTIME` | `/usr/bin/docker` | Container CLI: docker or podman. |
| `LABEL` | `pbs_jobid` | Label your launch wrapper puts on containers, with the job ID as value. |

## Install

```
qmgr -c "create hook remove_leftover_containers"
qmgr -c "set hook remove_leftover_containers event = execjob_end"
qmgr -c "set hook remove_leftover_containers alarm = 120"
qmgr -c "import hook remove_leftover_containers application/x-python default remove-leftover-containers.py"
qmgr -c "set hook remove_leftover_containers enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- It only finds containers that carry the label, so the wrapper that starts containers must add --label pbs_jobid=$PBS_JOBID.
- Apptainer and Singularity containers are ordinary child processes and need no such cleanup.

{% endraw %}
