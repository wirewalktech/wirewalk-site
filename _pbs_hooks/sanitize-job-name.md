---
layout: script
title: "Enforce a naming pattern for PBS jobs"
seo_title: "Enforce a naming pattern for PBS jobs"
description: "PBS queuejob hook that rejects job names that are too long or contain characters outside a safe set, keeping qstat output and file names clean."
summary: "Job names end up in output file names, accounting records and monitoring dashboards. Names with shell metacharacters or hundreds of characters break scripts that parse them."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "PBS queuejob hook"
code_language: python
filename: "sanitize-job-name.py"
download: /assets/pbs-hooks/sanitize-job-name.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job name restrictions", "pbs qsub -N validation", "pbs job name special characters", "pbs job name length"]
related:
  - { slug: restrict-output-paths, title: "Reject PBS jobs whose output cannot be delivered" }
  - { slug: reject-duplicate-queued-jobs, title: "Reject accidental duplicate PBS submissions" }
  - { slug: restrict-job-shell, title: "Restrict the shells PBS jobs may request" }
  - { slug: restrict-mail-domains, title: "Restrict PBS job mail to approved domains" }
  - { slug: enforce-cpus-per-gpu, title: "Enforce a CPU-to-GPU ratio in PBS GPU requests" }
---
{% raw %}
## What it does

- Reads Job_Name from the submission.
- Rejects names longer than MAX_LENGTH.
- Rejects names that do not match NAME_PATTERN.

## The script

[Download sanitize-job-name.py](/assets/pbs-hooks/sanitize-job-name.py){: .download-link} 43 lines, Python 3.

```python
# sanitize-job-name.py - Enforce a naming pattern for PBS jobs
#
# Job names end up in output file names, accounting records and monitoring
# dashboards. Names with shell metacharacters or hundreds of characters break
# scripts that parse them.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Longest job name accepted.
MAX_LENGTH = 64
# Regular expression a job name must match.
NAME_PATTERN = '^[A-Za-z0-9][A-Za-z0-9_.+=-]*$'
# ------------------------------------------------------------ END CONFIG


def main(e):
    name = str(e.job.Job_Name) if e.job.Job_Name else ""
    if not name:
        e.accept()
    if len(name) > MAX_LENGTH:
        e.reject("Job name is %d characters; the limit is %d."
                 % (len(name), MAX_LENGTH))
    if not re.match(NAME_PATTERN, name):
        e.reject("Job name '%s' has characters that are not allowed. Use "
                 "letters, digits and _ . + = -" % name)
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
| `MAX_LENGTH` | `64` | Longest job name accepted. |
| `NAME_PATTERN` | `^[A-Za-z0-9][A-Za-z0-9_.+=-]*$` | Regular expression a job name must match. |

## Install

```
qmgr -c "create hook sanitize_job_name"
qmgr -c "set hook sanitize_job_name event = queuejob"
qmgr -c "import hook sanitize_job_name application/x-python default sanitize-job-name.py"
qmgr -c "set hook sanitize_job_name enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
