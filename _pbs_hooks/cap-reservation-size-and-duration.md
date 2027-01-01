---
layout: script
title: "Cap the size and length of PBS reservations"
seo_title: "Cap the size and length of PBS reservations"
description: "PBS resvsub hook that rejects advance reservations that are too long, too large or start too far ahead for ordinary users, leaving operators unrestricted."
summary: "An unrestricted pbs_rsub lets one user fence off the cluster for a week. This hook bounds what a user reservation can take: how many cores, for how long and how far in the future."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: reservations-maintenance
category_title: "Reservations and maintenance windows"
kind_label: "PBS resvsub hook"
code_language: python
filename: "cap-reservation-size-and-duration.py"
download: /assets/pbs-hooks/cap-reservation-size-and-duration.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs_rsub limits", "pbs reservation max duration", "pbs resvsub hook", "pbs restrict advance reservations"]
related:
  - { slug: restrict-reservation-creators, title: "Restrict who can create PBS reservations" }
  - { slug: lock-reservation-times, title: "Stop users extending PBS reservations" }
  - { slug: hold-jobs-crossing-maintenance, title: "Keep PBS jobs from running into a maintenance window" }
  - { slug: submission-freeze-switch, title: "Freeze PBS job submission with a flag file" }
  - { slug: cap-exported-environment-size, title: "Cap the size of the environment passed to PBS jobs" }
---
{% raw %}
## What it does

- Reads the reservation's start time, duration and select statement.
- Rejects reservations longer than MAX_HOURS, larger than MAX_CORES or starting more than MAX_DAYS_AHEAD from now.
- Skips all checks for users in OPERATORS.

## The script

[Download cap-reservation-size-and-duration.py](/assets/pbs-hooks/cap-reservation-size-and-duration.py){: .download-link} 70 lines, Python 3.

```python
# cap-reservation-size-and-duration.py - Cap the size and length of PBS reservations
#
# An unrestricted pbs_rsub lets one user fence off the cluster for a week.
# This hook bounds what a user reservation can take: how many cores, for how
# long and how far in the future.
#
# Hook event: resvsub
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Longest user reservation in hours.
MAX_HOURS = 24
# Most cores a user reservation may hold.
MAX_CORES = 512
# Furthest ahead a user reservation may start.
MAX_DAYS_AHEAD = 30
# Users who may create any reservation.
OPERATORS = ['root']
# ------------------------------------------------------------ END CONFIG


def _cores(resv):
    try:
        sel = resv.Resource_List["select"]
    except Exception:
        sel = None
    total = 0
    for part in str(sel or "").split("+"):
        fields = part.split(":")
        if not fields or not fields[0]:
            continue
        count = int(fields.pop(0)) if fields[0].isdigit() else 1
        ncpus = 1
        for f in fields:
            if f.startswith("ncpus="):
                ncpus = int(f.split("=", 1)[1])
        total += count * ncpus
    return total


def main(e):
    if e.requestor in OPERATORS:
        e.accept()
    resv = e.resv
    dur = resv.reserve_duration
    if dur is not None and int(dur) > MAX_HOURS * 3600:
        e.reject("Reservations are limited to %d hours." % MAX_HOURS)
    start = resv.reserve_start
    if start is not None and int(start) > time.time() + MAX_DAYS_AHEAD * 86400:
        e.reject("Reservations can start at most %d days ahead." % MAX_DAYS_AHEAD)
    cores = _cores(resv)
    if cores > MAX_CORES:
        e.reject("Reservation asks for %d cores; the limit is %d."
                 % (cores, MAX_CORES))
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
| `MAX_HOURS` | `24` | Longest user reservation in hours. |
| `MAX_CORES` | `512` | Most cores a user reservation may hold. |
| `MAX_DAYS_AHEAD` | `30` | Furthest ahead a user reservation may start. |
| `OPERATORS` | `['root']` | Users who may create any reservation. |

## Install

```
qmgr -c "create hook cap_reservation_size_and_duration"
qmgr -c "set hook cap_reservation_size_and_duration event = resvsub"
qmgr -c "import hook cap_reservation_size_and_duration application/x-python default cap-reservation-size-and-duration.py"
qmgr -c "set hook cap_reservation_size_and_duration enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 5 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- A reservation given as start and end without a duration may not carry reserve_duration at resvsub time on every version; test with pbs_rsub -R ... -E ... before relying on the length check.

{% endraw %}
