---
layout: script
title: "Require a project on every PBS job"
seo_title: "Require a project on every PBS job"
description: "PBS queuejob hook that rejects jobs left on the placeholder project and optionally checks qsub -P against a list of known project names."
summary: "PBS assigns a placeholder project when the user gives none, so fairshare and reports lump that work together. This hook requires a real project and can restrict it to a known list."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: accounting-projects
category_title: "Accounts and projects"
kind_label: "PBS queuejob hook"
code_language: python
filename: "require-project.py"
download: /assets/pbs-hooks/require-project.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs require project", "pbs qsub -P mandatory", "pbs _pbs_project_default", "pbs project fairshare entity"]
related:
  - { slug: default-project-from-group, title: "Set the PBS project from the user's Unix group" }
  - { slug: require-account-string, title: "Require an account string on every PBS job" }
  - { slug: lock-account-after-submission, title: "Lock the PBS account and project after submission" }
  - { slug: check-allocation-balance, title: "Reject PBS jobs that exceed the project's allocation" }
---
{% raw %}
## What it does

- Reads the job's project attribute.
- Rejects when it is empty or equal to the PBS placeholder.
- If KNOWN_PROJECTS is not empty, rejects names that are not in it.

## The script

[Download require-project.py](/assets/pbs-hooks/require-project.py){: .download-link} 42 lines, Python 3.

```python
# require-project.py - Require a project on every PBS job
#
# PBS assigns a placeholder project when the user gives none, so fairshare and
# reports lump that work together. This hook requires a real project and can
# restrict it to a known list.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Allowed project names. Leave empty to accept any non-placeholder value.
KNOWN_PROJECTS = []
# Value PBS stores when no project is given.
PLACEHOLDER = '_pbs_project_default'
# Users that do not need a project.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def main(e):
    if e.requestor in EXEMPT_USERS:
        e.accept()
    project = str(e.job.project) if e.job.project else ""
    if not project or project == PLACEHOLDER:
        e.reject("No project given. Submit with: qsub -P <project> ...")
    if KNOWN_PROJECTS and project not in KNOWN_PROJECTS:
        e.reject("Unknown project '%s'." % project)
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
| `KNOWN_PROJECTS` | `[]` | Allowed project names. Leave empty to accept any non-placeholder value. |
| `PLACEHOLDER` | `_pbs_project_default` | Value PBS stores when no project is given. |
| `EXEMPT_USERS` | `['root']` | Users that do not need a project. |

## Install

```
qmgr -c "create hook require_project"
qmgr -c "set hook require_project event = queuejob"
qmgr -c "import hook require_project application/x-python default require-project.py"
qmgr -c "set hook require_project enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
