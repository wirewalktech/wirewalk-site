---
layout: script
title: "Clean a user's /tmp and /dev/shm files after PBS jobs"
seo_title: "Clean a user's /tmp and /dev/shm files after PBS jobs"
description: "PBS execjob_end hook that removes the job owner's files from /tmp and /dev/shm once that user has no processes left on the node."
summary: "Files left in /dev/shm consume memory until the node reboots, and /tmp fills until jobs fail. This hook clears a user's files when their last process on the node is gone, so concurrent jobs of the same user are not disturbed."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: node-setup-cleanup
category_title: "Node setup and cleanup"
kind_label: "PBS execjob_end hook"
code_language: python
filename: "clean-user-files-in-tmp.py"
download: /assets/pbs-hooks/clean-user-files-in-tmp.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs clean /dev/shm after job", "pbs epilogue clean tmp", "pbs node memory used by shm", "pbs tmp full"]
related:
  - { slug: remove-job-scratch-dir, title: "Remove the per-job scratch directory when a PBS job ends" }
  - { slug: kill-stray-user-processes, title: "Kill processes a PBS job left behind on the node" }
  - { slug: drop-page-cache-after-job, title: "Drop the page cache after whole-node PBS jobs" }
  - { slug: check-filesystems-before-job, title: "Check required filesystems before a PBS job starts" }
  - { slug: default-project-from-group, title: "Set the PBS project from the user's Unix group" }
---
{% raw %}
## What it does

- Looks up the UID of the job's user and skips system accounts.
- Checks /proc and does nothing if the user still has a process on the node.
- Removes top-level entries owned by that user in each directory of CLEAN_DIRS.

## The script

[Download clean-user-files-in-tmp.py](/assets/pbs-hooks/clean-user-files-in-tmp.py){: .download-link} 83 lines, Python 3.

```python
# clean-user-files-in-tmp.py - Clean a user's /tmp and /dev/shm files after PBS jobs
#
# Files left in /dev/shm consume memory until the node reboots, and /tmp fills
# until jobs fail. This hook clears a user's files when their last process on
# the node is gone, so concurrent jobs of the same user are not disturbed.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pwd
import shutil
import pbs

# ---------------------------------------------------------------- CONFIG
# Directories to clean.
CLEAN_DIRS = ['/tmp', '/dev/shm', '/var/tmp']
# Location of procfs.
PROC = '/proc'
# Never clean files of users below this UID.
MIN_UID = 1000
# ------------------------------------------------------------ END CONFIG


def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]


def _has_processes(uid):
    for pid in os.listdir(PROC):
        if pid.isdigit() and int(pid) != os.getpid():
            try:
                if os.stat(os.path.join(PROC, pid)).st_uid == uid:
                    return True
            except OSError:
                pass
    return False


def main(e):
    try:
        uid = pwd.getpwnam(_owner(e.job)).pw_uid
    except KeyError:
        e.accept()
    if uid < MIN_UID or _has_processes(uid):
        e.accept()
    removed = 0
    for top in CLEAN_DIRS:
        try:
            names = os.listdir(top)
        except OSError:
            continue
        for name in names:
            path = os.path.join(top, name)
            try:
                if os.lstat(path).st_uid != uid:
                    continue
                if os.path.isdir(path) and not os.path.islink(path):
                    shutil.rmtree(path)
                else:
                    os.unlink(path)
                removed += 1
            except OSError:
                pass
    if removed:
        pbs.logjobmsg(str(e.job.id), "%s: removed %d leftover entries"
                      % (e.hook_name, removed))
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
| `CLEAN_DIRS` | `['/tmp', '/dev/shm', '/var/tmp']` | Directories to clean. |
| `PROC` | `/proc` | Location of procfs. |
| `MIN_UID` | `1000` | Never clean files of users below this UID. |

## Install

```
qmgr -c "create hook clean_user_files_in_tmp"
qmgr -c "set hook clean_user_files_in_tmp event = execjob_end"
qmgr -c "set hook clean_user_files_in_tmp alarm = 120"
qmgr -c "import hook clean_user_files_in_tmp application/x-python default clean-user-files-in-tmp.py"
qmgr -c "set hook clean_user_files_in_tmp enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- A user logged in over ssh counts as having a process, so their files stay until they log out and another of their jobs ends.

{% endraw %}
