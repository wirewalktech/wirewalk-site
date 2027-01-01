---
layout: script
title: "Reject PBS jobs that export LD_PRELOAD and similar"
seo_title: "Reject PBS jobs that export LD_PRELOAD and similar"
description: "PBS queuejob hook that rejects jobs whose exported environment carries variables such as LD_PRELOAD or BASH_ENV that break programs on compute nodes."
summary: "qsub -V from a remote desktop or wrapper session copies variables like LD_PRELOAD that point at libraries missing on the compute nodes, and every command in the job then prints errors or crashes. This hook names the variable so the user can unset it."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "PBS queuejob hook"
code_language: python
filename: "reject-dangerous-env-vars.py"
download: /assets/pbs-hooks/reject-dangerous-env-vars.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qsub -V ld_preload", "pbs job error ld.so object cannot be preloaded", "pbs variable_list filter", "pbs environment hygiene"]
related:
  - { slug: cap-exported-environment-size, title: "Cap the size of the environment passed to PBS jobs" }
  - { slug: restrict-job-shell, title: "Restrict the shells PBS jobs may request" }
  - { slug: export-site-variables-at-launch, title: "Export site variables into every PBS job" }
  - { slug: sanitize-job-name, title: "Enforce a naming pattern for PBS jobs" }
---
{% raw %}
## What it does

- Looks through the job's Variable_List for names in BLOCKED_VARS.
- Ignores entries with an empty value.
- Rejects the job and names the offending variables.

## The script

[Download reject-dangerous-env-vars.py](/assets/pbs-hooks/reject-dangerous-env-vars.py){: .download-link} 42 lines, Python 3.

```python
# reject-dangerous-env-vars.py - Reject PBS jobs that export LD_PRELOAD and similar
#
# qsub -V from a remote desktop or wrapper session copies variables like
# LD_PRELOAD that point at libraries missing on the compute nodes, and every
# command in the job then prints errors or crashes. This hook names the
# variable so the user can unset it.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Variables that must not be exported into jobs.
BLOCKED_VARS = ['LD_PRELOAD', 'LD_AUDIT', 'BASH_ENV', 'ENV', 'PROMPT_COMMAND']
# Users allowed to export them.
EXEMPT_USERS = []
# ------------------------------------------------------------ END CONFIG


def main(e):
    env = e.job.Variable_List
    if not env or e.requestor in EXEMPT_USERS:
        e.accept()
    bad = [v for v in BLOCKED_VARS if v in env and str(env[v]) != ""]
    if bad:
        e.reject("The job exports %s, which breaks programs on the compute "
                 "nodes. Unset it before qsub, or do not use qsub -V."
                 % ", ".join(bad))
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
| `BLOCKED_VARS` | `['LD_PRELOAD', 'LD_AUDIT', 'BASH_ENV', 'ENV', 'PROMPT_COMMA…` | Variables that must not be exported into jobs. |
| `EXEMPT_USERS` | `[]` | Users allowed to export them. |

## Install

```
qmgr -c "create hook reject_dangerous_env_vars"
qmgr -c "set hook reject_dangerous_env_vars event = queuejob"
qmgr -c "import hook reject_dangerous_env_vars application/x-python default reject-dangerous-env-vars.py"
qmgr -c "set hook reject_dangerous_env_vars enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- This is a support aid, not a security control: the job runs as the user either way.

{% endraw %}
