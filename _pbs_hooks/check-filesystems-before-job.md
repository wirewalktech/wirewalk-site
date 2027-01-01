---
layout: script
title: "Check required filesystems before a PBS job starts"
seo_title: "Check required filesystems before a PBS job starts"
description: "PBS execjob_begin hook that verifies required mount points are mounted and writable on the node; if not, it offlines the node and requeues the job."
summary: "A node that lost its parallel filesystem mount accepts jobs and fails each one within seconds, draining the queue. This hook tests the mounts before every job and removes the node from service at the first failure."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: node-setup-cleanup
category_title: "Node setup and cleanup"
kind_label: "PBS execjob_begin hook"
code_language: python
filename: "check-filesystems-before-job.py"
download: /assets/pbs-hooks/check-filesystems-before-job.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs check mount before job", "pbs prologue filesystem check", "pbs black hole node", "pbs offline node lustre not mounted"]
related:
  - { slug: offline-node-on-failed-health-check, title: "Run a health script from PBS MoM and offline bad nodes" }
  - { slug: create-job-scratch-dir, title: "Create a per-job scratch directory on PBS nodes" }
  - { slug: rerun-job-on-node-failure, title: "Requeue PBS jobs that exit with infrastructure error codes" }
  - { slug: append-usage-summary-to-job-output, title: "Append a resource usage summary to PBS job output" }
  - { slug: check-gpus-before-job, title: "Check GPU health on the node before a PBS job starts" }
---
{% raw %}
## What it does

- Checks that every path in REQUIRED_MOUNTS is a mount point.
- Optionally creates and removes a small file in each directory of WRITE_TEST_DIRS.
- On failure, offlines the node with a comment, flags the job for rerun and rejects the start.

## The script

[Download check-filesystems-before-job.py](/assets/pbs-hooks/check-filesystems-before-job.py){: .download-link} 66 lines, Python 3.

```python
# check-filesystems-before-job.py - Check required filesystems before a PBS job starts
#
# A node that lost its parallel filesystem mount accepts jobs and fails each
# one within seconds, draining the queue. This hook tests the mounts before
# every job and removes the node from service at the first failure.
#
# Hook event: execjob_begin
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Paths that must be mount points.
REQUIRED_MOUNTS = ['/home', '/scratch']
# Directories where a write test is performed (as root).
WRITE_TEST_DIRS = []
# Prefix of the vnode comment set when the node is offlined.
COMMENT_PREFIX = 'fs-check: '
# ------------------------------------------------------------ END CONFIG


def _offline(e, reason):
    """Mark this host's vnode offline with a comment the admins can grep."""
    me = pbs.get_local_nodename()
    if me in e.vnode_list:
        vn = e.vnode_list[me]
        vn.state = pbs.ND_OFFLINE
        vn.comment = "%s%s" % (COMMENT_PREFIX, reason)
    pbs.logmsg(pbs.LOG_WARNING, "%s: offlining %s: %s" % (e.hook_name, me, reason))


def _problem():
    for path in REQUIRED_MOUNTS:
        if not os.path.ismount(path):
            return "%s is not mounted" % path
    for path in WRITE_TEST_DIRS:
        probe = os.path.join(path, ".pbs_fscheck.%d" % os.getpid())
        try:
            with open(probe, "w") as fh:
                fh.write("x")
            os.unlink(probe)
        except (IOError, OSError) as exc:
            return "%s is not writable (%s)" % (path, exc.strerror)
    return None


def main(e):
    reason = _problem()
    if reason is None:
        e.accept()
    _offline(e, reason)
    e.job.rerun()
    e.reject("%s on %s; job requeued" % (reason, pbs.get_local_nodename()))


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
| `REQUIRED_MOUNTS` | `['/home', '/scratch']` | Paths that must be mount points. |
| `WRITE_TEST_DIRS` | `[]` | Directories where a write test is performed (as root). |
| `COMMENT_PREFIX` | `fs-check: ` | Prefix of the vnode comment set when the node is offlined. |

## Install

```
qmgr -c "create hook check_filesystems_before_job"
qmgr -c "set hook check_filesystems_before_job event = execjob_begin"
qmgr -c "import hook check_filesystems_before_job application/x-python default check-filesystems-before-job.py"
qmgr -c "set hook check_filesystems_before_job enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- A hung NFS or Lustre mount can block the check itself until the hook alarm fires; PBS then treats the hook as failed according to its fail_action.
- Automounted paths are not mount points until first use; list the parent mount or use the write test instead.

{% endraw %}
