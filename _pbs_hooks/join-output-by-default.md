---
layout: script
title: "Join PBS stdout and stderr by default"
seo_title: "Join PBS stdout and stderr by default"
description: "PBS queuejob hook that sets Join_Path to oe when the user gave no -j option, halving the number of output files that jobs leave behind."
summary: "By default every job writes separate .o and .e files, which doubles file counts on shared filesystems and splits error messages from their context. This hook merges them unless the user chose otherwise."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS queuejob hook"
code_language: python
filename: "join-output-by-default.py"
download: /assets/pbs-hooks/join-output-by-default.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs join stdout stderr", "pbs -j oe default", "pbs too many output files", "pbs join_path hook"]
related:
  - { slug: restrict-output-paths, title: "Reject PBS jobs whose output cannot be delivered" }
  - { slug: sanitize-job-name, title: "Enforce a naming pattern for PBS jobs" }
  - { slug: default-walltime-by-queue, title: "Set a default PBS walltime per queue" }
  - { slug: enable-shrink-to-fit, title: "Turn long PBS jobs into shrink-to-fit jobs" }
---
{% raw %}
## What it does

- Checks whether the job sets Join_Path or an explicit Error_Path.
- If neither is set, sets Join_Path to the configured value.
- Skips interactive jobs, which have no output files.

## The script

[Download join-output-by-default.py](/assets/pbs-hooks/join-output-by-default.py){: .download-link} 35 lines, Python 3.

```python
# join-output-by-default.py - Join PBS stdout and stderr by default
#
# By default every job writes separate .o and .e files, which doubles file
# counts on shared filesystems and splits error messages from their context.
# This hook merges them unless the user chose otherwise.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Value for Join_Path: oe merges stderr into stdout, eo the reverse.
JOIN_VALUE = 'oe'
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    if job.interactive or job.Join_Path or job.Error_Path:
        e.accept()
    job.Join_Path = JOIN_VALUE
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
| `JOIN_VALUE` | `oe` | Value for Join_Path: oe merges stderr into stdout, eo the reverse. |

## Install

```
qmgr -c "create hook join_output_by_default"
qmgr -c "set hook join_output_by_default event = queuejob"
qmgr -c "import hook join_output_by_default application/x-python default join-output-by-default.py"
qmgr -c "set hook join_output_by_default enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
