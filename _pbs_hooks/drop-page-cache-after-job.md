---
layout: script
title: "Drop the page cache after whole-node PBS jobs"
seo_title: "Drop the page cache after whole-node PBS jobs"
description: "PBS execjob_end hook that syncs and drops the Linux page cache after jobs in whole-node queues, so the next job starts with clean, free memory."
summary: "After an I/O-heavy job most of a node's memory is page cache, spread unevenly over NUMA nodes. The next job then gets remote or fragmented memory and runs slower. Dropping the cache between whole-node jobs removes that run-to-run variation."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: node-setup-cleanup
category_title: "Node setup and cleanup"
kind_label: "PBS execjob_end hook"
code_language: python
filename: "drop-page-cache-after-job.py"
download: /assets/pbs-hooks/drop-page-cache-after-job.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs drop caches epilogue", "pbs page cache between jobs", "pbs numa memory fragmentation", "pbs performance variation between runs"]
related:
  - { slug: clean-user-files-in-tmp, title: "Clean a user's /tmp and /dev/shm files after PBS jobs" }
  - { slug: remove-job-scratch-dir, title: "Remove the per-job scratch directory when a PBS job ends" }
  - { slug: set-cpu-governor-for-jobs, title: "Switch the CPU governor when PBS jobs start and end" }
  - { slug: check-filesystems-before-job, title: "Check required filesystems before a PBS job starts" }
  - { slug: require-whole-node-core-counts, title: "Require whole-node core counts in a PBS queue" }
---
{% raw %}
## What it does

- Acts only for jobs in queues listed in WHOLE_NODE_QUEUES, where no other job shares the node.
- Calls sync, then writes DROP_VALUE to the drop_caches control file.
- Logs failures and never blocks job end.

## The script

[Download drop-page-cache-after-job.py](/assets/pbs-hooks/drop-page-cache-after-job.py){: .download-link} 47 lines, Python 3.

```python
# drop-page-cache-after-job.py - Drop the page cache after whole-node PBS jobs
#
# After an I/O-heavy job most of a node's memory is page cache, spread
# unevenly over NUMA nodes. The next job then gets remote or fragmented memory
# and runs slower. Dropping the cache between whole-node jobs removes that
# run-to-run variation.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Queues whose jobs have the node to themselves.
WHOLE_NODE_QUEUES = ['wholenode', 'mpi']
# Kernel control file.
DROP_FILE = '/proc/sys/vm/drop_caches'
# 1 = page cache, 2 = dentries and inodes, 3 = both.
DROP_VALUE = '3'
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue not in WHOLE_NODE_QUEUES:
        e.accept()
    try:
        os.sync()
        with open(DROP_FILE, "w") as fh:
            fh.write(DROP_VALUE + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "%s: cannot drop caches: %s" % (e.hook_name, exc))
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
| `WHOLE_NODE_QUEUES` | `['wholenode', 'mpi']` | Queues whose jobs have the node to themselves. |
| `DROP_FILE` | `/proc/sys/vm/drop_caches` | Kernel control file. |
| `DROP_VALUE` | `3` | 1 = page cache, 2 = dentries and inodes, 3 = both. |

## Install

```
qmgr -c "create hook drop_page_cache_after_job"
qmgr -c "set hook drop_page_cache_after_job event = execjob_end"
qmgr -c "set hook drop_page_cache_after_job alarm = 120"
qmgr -c "import hook drop_page_cache_after_job application/x-python default drop-page-cache-after-job.py"
qmgr -c "set hook drop_page_cache_after_job enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- On shared nodes this would slow down the other jobs' I/O, which is why the hook is limited to whole-node queues.
- Dropping caches on a node with a lot of dirty data can take tens of seconds.

{% endraw %}
