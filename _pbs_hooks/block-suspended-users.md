---
layout: script
title: "Block PBS submissions from suspended users"
seo_title: "Block PBS submissions from suspended users"
description: "PBS queuejob hook that rejects jobs from users listed in a suspension file, showing each user the reason and contact given for their entry."
summary: "When an account is suspended for policy or security reasons the user should get a clear message, not a silent ACL denial. This hook reads a small file of suspended users and their reasons."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "PBS queuejob hook"
code_language: python
filename: "block-suspended-users.py"
download: /assets/pbs-hooks/block-suspended-users.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs block user", "pbs suspend user submissions", "pbs acl_users deny message", "pbs ban user hook"]
related:
  - { slug: block-system-users, title: "Block root and system accounts from running PBS jobs" }
  - { slug: submission-freeze-switch, title: "Freeze PBS job submission with a flag file" }
  - { slug: restrict-submit-hosts, title: "Allow PBS job submission only from login nodes" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large PBS jobs only outside business hours" }
  - { slug: restrict-qalter-walltime-increase, title: "Stop users extending PBS walltime with qalter" }
---
{% raw %}
## What it does

- Reads the suspension file: user name, optional expiry date, then a free-text reason.
- Ignores entries whose expiry date has passed.
- Rejects submissions from listed users with the reason from the file.

## The script

[Download block-suspended-users.py](/assets/pbs-hooks/block-suspended-users.py){: .download-link} 52 lines, Python 3.

```python
# block-suspended-users.py - Block PBS submissions from suspended users
#
# When an account is suspended for policy or security reasons the user should
# get a clear message, not a silent ACL denial. This hook reads a small file
# of suspended users and their reasons.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Lines of 'user YYYY-MM-DD|- reason text'. '-' means no expiry.
SUSPEND_FILE = '/var/spool/pbs/site/suspended_users'
# Who the user should contact, shown in the message.
CONTACT = 'the administrators'
# ------------------------------------------------------------ END CONFIG


def main(e):
    today = time.strftime("%Y-%m-%d", time.localtime(time.time()))
    try:
        fh = open(SUSPEND_FILE)
    except (IOError, OSError):
        e.accept()  # no file means nobody is suspended
    with fh:
        for line in fh:
            parts = line.split(None, 2)
            if len(parts) < 2 or parts[0].startswith("#"):
                continue
            user, until = parts[0], parts[1]
            reason = parts[2].strip() if len(parts) > 2 else "no reason recorded"
            if user != e.requestor:
                continue
            if until != "-" and until < today:
                continue
            e.reject("Your account is suspended from submitting jobs: %s. "
                     "Contact %s." % (reason, CONTACT))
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
| `SUSPEND_FILE` | `/var/spool/pbs/site/suspended_users` | Lines of 'user YYYY-MM-DD\|- reason text'. '-' means no expiry. |
| `CONTACT` | `the administrators` | Who the user should contact, shown in the message. |

## Install

```
qmgr -c "create hook block_suspended_users"
qmgr -c "set hook block_suspended_users event = queuejob"
qmgr -c "import hook block_suspended_users application/x-python default block-suspended-users.py"
qmgr -c "set hook block_suspended_users enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- This stops new submissions only. Jobs already queued or running are untouched; use qhold or qdel for those.

{% endraw %}
