---
layout: script
title: "Restrict who can create PBS reservations"
seo_title: "Restrict who can create PBS reservations"
description: "PBS resvsub hook that allows advance reservations only from listed users or Unix groups and blocks standing reservations for everyone else."
summary: "Reservations take resources out of the scheduler's hands, so most sites want them created by staff or by a few trusted project leads. This hook applies a user and group allow list with a useful message."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: reservations-maintenance
category_title: "Reservations and maintenance windows"
kind_label: "PBS resvsub hook"
code_language: python
filename: "restrict-reservation-creators.py"
download: /assets/pbs-hooks/restrict-reservation-creators.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs who can create reservations", "pbs acl_resv_users", "pbs standing reservation restrict", "pbs_rsub permission"]
related:
  - { slug: cap-reservation-size-and-duration, title: "Cap the size and length of PBS reservations" }
  - { slug: lock-reservation-times, title: "Stop users extending PBS reservations" }
  - { slug: submission-freeze-switch, title: "Freeze PBS job submission with a flag file" }
  - { slug: hold-jobs-crossing-maintenance, title: "Keep PBS jobs from running into a maintenance window" }
  - { slug: restrict-mail-domains, title: "Restrict PBS job mail to approved domains" }
---
{% raw %}
## What it does

- Accepts requestors in ALLOWED_USERS or in a group from ALLOWED_GROUPS.
- Rejects everyone else with the contact to ask.
- Rejects standing (recurring) reservations unless the requestor is in STANDING_USERS.

## The script

[Download restrict-reservation-creators.py](/assets/pbs-hooks/restrict-reservation-creators.py){: .download-link} 61 lines, Python 3.

```python
# restrict-reservation-creators.py - Restrict who can create PBS reservations
#
# Reservations take resources out of the scheduler's hands, so most sites want
# them created by staff or by a few trusted project leads. This hook applies a
# user and group allow list with a useful message.
#
# Hook event: resvsub
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import grp
import pwd
import pbs

# ---------------------------------------------------------------- CONFIG
# Users who may create reservations.
ALLOWED_USERS = ['root']
# Unix groups whose members may create reservations.
ALLOWED_GROUPS = ['hpcstaff']
# Users who may create standing reservations.
STANDING_USERS = ['root']
# Who to ask for a reservation.
CONTACT = 'the administrators'
# ------------------------------------------------------------ END CONFIG


def _in_groups(user, groups):
    try:
        primary = grp.getgrgid(pwd.getpwnam(user).pw_gid).gr_name
    except KeyError:
        primary = None
    for name in groups:
        if name == primary:
            return True
        try:
            if user in grp.getgrnam(name).gr_mem:
                return True
        except KeyError:
            pass
    return False


def main(e):
    user = e.requestor
    if user not in ALLOWED_USERS and not _in_groups(user, ALLOWED_GROUPS):
        e.reject("You are not allowed to create reservations. Ask %s." % CONTACT)
    resv = e.resv
    if (resv.reserve_standing or resv.reserve_rrule) and user not in STANDING_USERS:
        e.reject("Standing reservations can only be created by %s." % CONTACT)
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
| `ALLOWED_USERS` | `['root']` | Users who may create reservations. |
| `ALLOWED_GROUPS` | `['hpcstaff']` | Unix groups whose members may create reservations. |
| `STANDING_USERS` | `['root']` | Users who may create standing reservations. |
| `CONTACT` | `the administrators` | Who to ask for a reservation. |

## Install

```
qmgr -c "create hook restrict_reservation_creators"
qmgr -c "set hook restrict_reservation_creators event = resvsub"
qmgr -c "import hook restrict_reservation_creators application/x-python default restrict-reservation-creators.py"
qmgr -c "set hook restrict_reservation_creators enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The server's acl_resv_users and acl_resv_groups give the same allow list natively; the hook adds the standing-reservation rule and the message.

{% endraw %}
