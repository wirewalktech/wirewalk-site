---
layout: script
title: "Set the PBS project from the user's Unix group"
seo_title: "Set the PBS project from the user's Unix group"
description: "PBS queuejob hook that fills in the job project from a group-to-project map when the user did not pass -P, so accounting records are never blank."
summary: "Jobs submitted without -P carry the placeholder project and fall out of usage reports. This hook assigns a project from the submitter's primary group."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "PBS queuejob hook"
code_language: python
filename: "default-project-from-group.py"
download: /assets/pbs-hooks/default-project-from-group.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs default project", "pbs -P project hook", "pbs _pbs_project_default", "pbs accounting project from group"]
related:
  - { slug: require-project, title: "Require a project on every PBS job" }
  - { slug: require-account-string, title: "Require an account string on every PBS job" }
  - { slug: validate-account-from-file, title: "Check PBS account strings against a membership file" }
  - { slug: set-omp-threads-at-launch, title: "Set OMP_NUM_THREADS from the PBS allocation" }
  - { slug: route-by-unix-group, title: "Route PBS jobs to a queue by Unix group" }
---
{% raw %}
## What it does

- Leaves jobs alone when the user set a real project.
- Resolves the requestor's primary group on the server host.
- Sets the project from GROUP_TO_PROJECT, or to the group name itself if USE_GROUP_NAME is True.

## The script

[Download default-project-from-group.py](/assets/pbs-hooks/default-project-from-group.py){: .download-link} 48 lines, Python 3.

```python
# default-project-from-group.py - Set the PBS project from the user's Unix group
#
# Jobs submitted without -P carry the placeholder project and fall out of
# usage reports. This hook assigns a project from the submitter's primary
# group.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import grp
import pwd
import pbs

# ---------------------------------------------------------------- CONFIG
# Map of Unix group to project name.
GROUP_TO_PROJECT = {'chem': 'proj123', 'physics': 'proj456'}
# For groups not in the map, use the group name as the project.
USE_GROUP_NAME = True
# Value PBS stores when no project is given.
PLACEHOLDER = '_pbs_project_default'
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    current = str(job.project) if job.project else ""
    if current and current != PLACEHOLDER:
        e.accept()
    try:
        group = grp.getgrgid(pwd.getpwnam(e.requestor).pw_gid).gr_name
    except KeyError:
        e.accept()
    project = GROUP_TO_PROJECT.get(group, group if USE_GROUP_NAME else None)
    if project:
        job.project = project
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
| `GROUP_TO_PROJECT` | `{'chem': 'proj123', 'physics': 'proj456'}` | Map of Unix group to project name. |
| `USE_GROUP_NAME` | `True` | For groups not in the map, use the group name as the project. |
| `PLACEHOLDER` | `_pbs_project_default` | Value PBS stores when no project is given. |

## Install

```
qmgr -c "create hook default_project_from_group"
qmgr -c "set hook default_project_from_group event = queuejob"
qmgr -c "import hook default_project_from_group application/x-python default default-project-from-group.py"
qmgr -c "set hook default_project_from_group enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The group lookup runs on the server host, so the server must resolve the same users and groups as the login nodes.

{% endraw %}
