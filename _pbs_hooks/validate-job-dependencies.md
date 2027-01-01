---
layout: script
title: "Validate PBS job dependencies at submission"
seo_title: "Validate PBS job dependencies at submission"
description: "PBS queuejob hook that checks every job ID named in -W depend exists and belongs to the submitter, so jobs do not wait forever on a typo."
summary: "A dependency on a job ID that never existed, or that belongs to someone else, leaves the new job held with no obvious reason. This hook checks the IDs while the user is still looking at the terminal."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "validate-job-dependencies.py"
download: /assets/pbs-hooks/validate-job-dependencies.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs depend afterok invalid job id", "pbs job held dependency", "pbs validate -W depend", "pbs dependency hook"]
related:
  - { slug: require-walltime, title: "Require a walltime on every PBS job" }
  - { slug: limit-queued-core-hours-per-user, title: "Limit the core-hours one user can have queued in PBS" }
  - { slug: log-submissions-as-json, title: "Log every PBS job submission as a JSON line" }
  - { slug: cap-deferred-start-time, title: "Limit how far ahead PBS jobs can be deferred" }
  - { slug: lock-account-after-submission, title: "Lock the PBS account and project after submission" }
---
{% raw %}
## What it does

- Parses the depend attribute into type and job ID pairs.
- Looks each job up on the server and rejects if it is unknown.
- Optionally rejects dependencies on other users' jobs and caps the number of dependencies.

## The script

[Download validate-job-dependencies.py](/assets/pbs-hooks/validate-job-dependencies.py){: .download-link} 53 lines, Python 3.

```python
# validate-job-dependencies.py - Validate PBS job dependencies at submission
#
# A dependency on a job ID that never existed, or that belongs to someone
# else, leaves the new job held with no obvious reason. This hook checks the
# IDs while the user is still looking at the terminal.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Reject dependencies on jobs owned by another user.
REQUIRE_SAME_OWNER = True
# Largest number of job IDs in one depend list.
MAX_DEPENDENCIES = 50
# ------------------------------------------------------------ END CONFIG


def main(e):
    dep = e.job.depend
    if not dep:
        e.accept()
    ids = []
    for clause in str(dep).split(","):
        parts = clause.split(":")
        if parts[0] == "on":
            continue  # "on:count" carries a number, not job IDs
        ids.extend(p for p in parts[1:] if p)
    if len(ids) > MAX_DEPENDENCIES:
        e.reject("Too many dependencies (%d, limit %d)." % (len(ids), MAX_DEPENDENCIES))
    for jid in ids:
        jid = jid.split("@")[0]
        other = pbs.server().job(jid)
        if other is None:
            e.reject("Dependency on job %s, which does not exist (finished jobs "
                     "cannot be depended on)." % jid)
        owner = str(other.Job_Owner or "").split("@")[0]
        if REQUIRE_SAME_OWNER and owner != e.requestor:
            e.reject("Dependency on job %s, which belongs to %s." % (jid, owner))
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
| `REQUIRE_SAME_OWNER` | `True` | Reject dependencies on jobs owned by another user. |
| `MAX_DEPENDENCIES` | `50` | Largest number of job IDs in one depend list. |

## Install

```
qmgr -c "create hook validate_job_dependencies"
qmgr -c "set hook validate_job_dependencies event = queuejob"
qmgr -c "import hook validate_job_dependencies application/x-python default validate-job-dependencies.py"
qmgr -c "set hook validate_job_dependencies enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- With job history enabled, finished jobs may still be returned by the server; the hook then accepts a dependency that PBS itself may reject.

{% endraw %}
