---
layout: script
title: "Stop users extending PBS reservations"
seo_title: "Stop users extending PBS reservations"
description: "PBS modifyresv hook that rejects pbs_ralter requests from ordinary users that lengthen a reservation or move its end later than originally granted."
summary: "Limits checked when a reservation is created can be undone with pbs_ralter. This hook lets users shorten a reservation but not extend it."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: reservations-maintenance
category_title: "Reservations and maintenance windows"
kind_label: "PBS modifyresv hook"
code_language: python
filename: "lock-reservation-times.py"
download: /assets/pbs-hooks/lock-reservation-times.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs_ralter restrict", "pbs modifyresv hook", "pbs extend reservation", "pbs reservation end time change"]
related:
  - { slug: cap-reservation-size-and-duration, title: "Cap the size and length of PBS reservations" }
  - { slug: restrict-reservation-creators, title: "Restrict who can create PBS reservations" }
  - { slug: restrict-qalter-walltime-increase, title: "Stop users extending PBS walltime with qalter" }
  - { slug: hold-jobs-crossing-maintenance, title: "Keep PBS jobs from running into a maintenance window" }
  - { slug: restrict-qmove-destinations, title: "Control which PBS queues users can qmove jobs into" }
---
{% raw %}
## What it does

- Ignores requests from the server, scheduler and listed operators.
- Compares the new end time and duration in the request with the reservation's current values.
- Rejects the change if either grows.

## The script

[Download lock-reservation-times.py](/assets/pbs-hooks/lock-reservation-times.py){: .download-link} 46 lines, Python 3.

```python
# lock-reservation-times.py - Stop users extending PBS reservations
#
# Limits checked when a reservation is created can be undone with pbs_ralter.
# This hook lets users shorten a reservation but not extend it.
#
# Hook event: modifyresv
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Users who may alter reservations freely.
OPERATORS = ['root']
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def _grew(new, old):
    return new is not None and old is not None and int(new) > int(old)


def main(e):
    if _is_system(e) or e.requestor in OPERATORS:
        e.accept()
    new, old = e.resv, e.resv_o
    if _grew(new.reserve_end, old.reserve_end) or \
            _grew(new.reserve_duration, old.reserve_duration):
        e.reject("Reservations can be shortened but not extended. Ask the "
                 "operators if you need more time.")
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
| `OPERATORS` | `['root']` | Users who may alter reservations freely. |

## Install

```
qmgr -c "create hook lock_reservation_times"
qmgr -c "set hook lock_reservation_times event = modifyresv"
qmgr -c "import hook lock_reservation_times application/x-python default lock-reservation-times.py"
qmgr -c "set hook lock_reservation_times enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The modifyresv event exists in current OpenPBS; older PBS Professional versions do not have it.

{% endraw %}
