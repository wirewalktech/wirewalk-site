---
layout: script
title: "Block root and system accounts from running PBS jobs"
seo_title: "Block root and system accounts from running PBS jobs"
description: "PBS queuejob hook that rejects submissions from root, low-UID service accounts and a deny list, keeping system identities out of the batch queue."
summary: "Jobs run as root or as a service account bypass quotas and leave files other users cannot clean up. This hook refuses them at submission unless the account is explicitly allowed."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "block-system-users.py"
download: /assets/pbs-hooks/block-system-users.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs block root jobs", "pbs acl_roots", "pbs deny user submit", "pbs system account job"]
related:
  - { slug: restrict-submit-hosts, title: "Allow PBS job submission only from login nodes" }
  - { slug: block-suspended-users, title: "Block PBS submissions from suspended users" }
  - { slug: require-account-string, title: "Require an account string on every PBS job" }
  - { slug: cap-exported-environment-size, title: "Cap the size of the environment passed to PBS jobs" }
  - { slug: hold-jobs-crossing-maintenance, title: "Keep PBS jobs from running into a maintenance window" }
---
{% raw %}
## What it does

- Rejects requestors on the DENY_USERS list.
- Looks up the requestor's UID on the server host and rejects UIDs below MIN_UID.
- Accepts accounts listed in ALLOW_USERS regardless of UID.

## The script

[Download block-system-users.py](/assets/pbs-hooks/block-system-users.py){: .download-link} 49 lines, Python 3.

```python
# block-system-users.py - Block root and system accounts from running PBS jobs
#
# Jobs run as root or as a service account bypass quotas and leave files other
# users cannot clean up. This hook refuses them at submission unless the
# account is explicitly allowed.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pwd
import pbs

# ---------------------------------------------------------------- CONFIG
# Lowest UID allowed to submit jobs.
MIN_UID = 1000
# Accounts that may never submit.
DENY_USERS = ['root', 'nobody']
# Service accounts allowed even though their UID is low.
ALLOW_USERS = []
# ------------------------------------------------------------ END CONFIG


def main(e):
    user = e.requestor
    if user in ALLOW_USERS:
        e.accept()
    if user in DENY_USERS:
        e.reject("User '%s' is not allowed to submit jobs." % user)
    try:
        uid = pwd.getpwnam(user).pw_uid
    except KeyError:
        # Unknown on the server host (for example a remote realm): let PBS decide.
        e.accept()
    if uid < MIN_UID:
        e.reject("Account '%s' (uid %d) is a system account and cannot submit "
                 "jobs." % (user, uid))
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
| `MIN_UID` | `1000` | Lowest UID allowed to submit jobs. |
| `DENY_USERS` | `['root', 'nobody']` | Accounts that may never submit. |
| `ALLOW_USERS` | `[]` | Service accounts allowed even though their UID is low. |

## Install

```
qmgr -c "create hook block_system_users"
qmgr -c "set hook block_system_users event = queuejob"
qmgr -c "import hook block_system_users application/x-python default block-system-users.py"
qmgr -c "set hook block_system_users enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
