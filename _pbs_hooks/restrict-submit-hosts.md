---
layout: script
title: "Allow PBS job submission only from login nodes"
seo_title: "Allow PBS job submission only from login nodes"
description: "PBS queuejob hook that rejects qsub from hosts not matching an allowed pattern, for example from inside running jobs on compute nodes."
summary: "Jobs that submit jobs from compute nodes can multiply without limit and bypass login-node controls. This hook accepts submissions only from hosts you name."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "restrict-submit-hosts.py"
download: /assets/pbs-hooks/restrict-submit-hosts.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs restrict qsub host", "pbs submit from compute node", "pbs acl_hosts hook", "pbs recursive job submission"]
related:
  - { slug: block-system-users, title: "Block root and system accounts from running PBS jobs" }
  - { slug: throttle-submission-rate, title: "Throttle PBS job submissions per user per minute" }
  - { slug: log-submissions-as-json, title: "Log every PBS job submission as a JSON line" }
  - { slug: cap-exported-environment-size, title: "Cap the size of the environment passed to PBS jobs" }
  - { slug: lock-account-after-submission, title: "Lock the PBS account and project after submission" }
---
{% raw %}
## What it does

- Reads the requestor host of the submission event.
- Matches it against the regular expressions in ALLOWED_HOST_PATTERNS.
- Rejects when nothing matches, unless the user is exempt.

## The script

[Download restrict-submit-hosts.py](/assets/pbs-hooks/restrict-submit-hosts.py){: .download-link} 41 lines, Python 3.

```python
# restrict-submit-hosts.py - Allow PBS job submission only from login nodes
#
# Jobs that submit jobs from compute nodes can multiply without limit and
# bypass login-node controls. This hook accepts submissions only from hosts
# you name.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Regular expressions matched against the submitting host name.
ALLOWED_HOST_PATTERNS = ['^login\\d+', '^pbs-server']
# Users allowed to submit from anywhere.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def main(e):
    host = e.requestor_host or ""
    if e.requestor in EXEMPT_USERS:
        e.accept()
    for pat in ALLOWED_HOST_PATTERNS:
        if re.search(pat, host):
            e.accept()
    e.reject("Job submission from host '%s' is not allowed. Submit from a "
             "login node." % host)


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
| `ALLOWED_HOST_PATTERNS` | `['^login\\d+', '^pbs-server']` | Regular expressions matched against the submitting host name. |
| `EXEMPT_USERS` | `['root']` | Users allowed to submit from anywhere. |

## Install

```
qmgr -c "create hook restrict_submit_hosts"
qmgr -c "set hook restrict_submit_hosts event = queuejob"
qmgr -c "import hook restrict_submit_hosts application/x-python default restrict-submit-hosts.py"
qmgr -c "set hook restrict_submit_hosts enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- Workflow engines that submit follow-up jobs from inside a job will break; give them a service host or use job dependencies.
- The server-side acl_hosts attribute does a similar job without a hook but gives no custom message.

{% endraw %}
