---
layout: script
title: "Route PBS jobs to a queue by Unix group"
seo_title: "Route PBS jobs to a queue by Unix group"
description: "PBS queuejob hook that places jobs in a group-specific queue when the submitter belongs to a mapped Unix group and did not name a queue."
summary: "Groups that bought nodes expect their jobs to land on them without remembering a queue name. This hook maps group membership to a queue at submission."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "PBS queuejob hook"
code_language: python
filename: "route-by-unix-group.py"
download: /assets/pbs-hooks/route-by-unix-group.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs queue per group", "pbs condo nodes queue", "pbs route by group", "pbs acl_groups routing"]
related:
  - { slug: block-direct-submission-to-execution-queues, title: "Force PBS submissions through the routing queue" }
  - { slug: default-project-from-group, title: "Set the PBS project from the user's Unix group" }
  - { slug: route-by-core-count, title: "Route PBS jobs by total core count" }
  - { slug: restrict-qmove-destinations, title: "Control which PBS queues users can qmove jobs into" }
  - { slug: cap-walltime-by-queue, title: "Cap PBS job walltime per queue" }
---
{% raw %}
## What it does

- Only acts on jobs that named no queue.
- Collects the requestor's primary and supplementary groups on the server host.
- Uses the first GROUP_QUEUES entry that matches, in the order listed.

## The script

[Download route-by-unix-group.py](/assets/pbs-hooks/route-by-unix-group.py){: .download-link} 58 lines, Python 3.

```python
# route-by-unix-group.py - Route PBS jobs to a queue by Unix group
#
# Groups that bought nodes expect their jobs to land on them without
# remembering a queue name. This hook maps group membership to a queue at
# submission.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import grp
import pwd
import pbs

# ---------------------------------------------------------------- CONFIG
# Ordered list of [unix group, queue]. First match wins.
GROUP_QUEUES = [['chem', 'chem-q'], ['physics', 'phys-q']]
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def _groups(user):
    try:
        pw = pwd.getpwnam(user)
    except KeyError:
        return set()
    names = set([grp.getgrgid(pw.pw_gid).gr_name])
    names.update(g.gr_name for g in grp.getgrall() if user in g.gr_mem)
    return names


def main(e):
    job = e.job
    if _qname(job):
        e.accept()
    mine = _groups(e.requestor)
    for group, queue in GROUP_QUEUES:
        if group in mine:
            dest = pbs.server().queue(queue)
            if dest is not None:
                job.queue = dest
            break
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
| `GROUP_QUEUES` | `[['chem', 'chem-q'], ['physics', 'phys-q']]` | Ordered list of [unix group, queue]. First match wins. |

## Install

```
qmgr -c "create hook route_by_unix_group"
qmgr -c "set hook route_by_unix_group event = queuejob"
qmgr -c "import hook route_by_unix_group application/x-python default route-by-unix-group.py"
qmgr -c "set hook route_by_unix_group enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- grp.getgrall() can be slow against large LDAP directories; raise the hook alarm or cache group data if submissions slow down.

{% endraw %}
