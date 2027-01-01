---
layout: script
title: "Send a daily digest of PBS nodes that stay down"
seo_title: "Send a daily digest of PBS nodes that stay down"
description: "PBS periodic server hook that mails a once-a-day list of vnodes that have been down or offline for more than a set number of hours, with comments."
summary: "Nodes go offline for a quick fix and are forgotten, and capacity quietly shrinks. A daily list of long-unavailable nodes, with the comment that explains each, keeps them from being lost."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: audit-notify
category_title: "Accounting, audit and notifications"
kind_label: "PBS periodic hook"
code_language: python
filename: "report-long-down-nodes.py"
download: /assets/pbs-hooks/report-long-down-nodes.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs down nodes report", "pbs offline nodes email", "pbs periodic hook vnodes", "pbs forgotten offline nodes"]
related:
  - { slug: log-node-state-changes, title: "Log PBS node state transitions" }
  - { slug: report-stuck-queued-jobs, title: "Report PBS jobs that have been queued for too long" }
  - { slug: summarize-offline-nodes, title: "Summarize offline and down PBS nodes with reasons" }
  - { slug: log-submissions-as-json, title: "Log every PBS job submission as a JSON line" }
  - { slug: check-infiniband-link, title: "Offline PBS nodes whose InfiniBand link is down" }
---
{% raw %}
## What it does

- Walks the server's vnodes and picks those with the down or offline bit set.
- Keeps those whose last state change is older than MIN_HOURS.
- Mails the list at most once per calendar day, tracked in a state file.

## The script

[Download report-long-down-nodes.py](/assets/pbs-hooks/report-long-down-nodes.py){: .download-link} 78 lines, Python 3.

```python
# report-long-down-nodes.py - Send a daily digest of PBS nodes that stay down
#
# Nodes go offline for a quick fix and are forgotten, and capacity quietly
# shrinks. A daily list of long-unavailable nodes, with the comment that
# explains each, keeps them from being lost.
#
# Hook event: periodic
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# How long a node must have been unavailable to be listed.
MIN_HOURS = 24
# Recipient.
MAIL_TO = 'hpc-admins@example.org'
# Path to the sendmail binary on the server host.
SENDMAIL = '/usr/sbin/sendmail'
# Remembers the day the last digest was sent.
STATE_FILE = '/var/spool/pbs/site/down_nodes_digest.state'
# ------------------------------------------------------------ END CONFIG


def _mail(subject, body):
    """Send a plain-text mail through the local sendmail binary."""
    msg = "To: %s\nSubject: %s\n\n%s\n" % (MAIL_TO, subject, body)
    try:
        subprocess.run([SENDMAIL, "-t"], input=msg, universal_newlines=True,
                       timeout=20, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
    except Exception as exc:
        pbs.logmsg(pbs.LOG_WARNING, "cannot send mail: %s" % exc)


def main(e):
    now = time.time()
    today = time.strftime("%Y-%m-%d", time.localtime(now))
    try:
        with open(STATE_FILE) as fh:
            if fh.read().strip() == today:
                e.accept()
    except (IOError, OSError):
        pass
    bad = pbs.ND_STATE_DOWN | pbs.ND_STATE_OFFLINE
    lines = []
    for vn in pbs.server().vnodes():
        if not int(vn.state or 0) & bad:
            continue
        changed = int(vn.last_state_change_time or 0)
        hours = (now - changed) / 3600.0 if changed else None
        if hours is None or hours >= MIN_HOURS:
            lines.append("%-16s %-28s %8s h  %s" % (
                vn.name, ",".join(s.replace("ND_STATE_", "").lower()
                                  for s in vn.extract_state_strs()),
                "?" if hours is None else "%.0f" % hours, vn.comment or ""))
    if lines:
        _mail("PBS: %d node(s) unavailable for over %d hours" % (len(lines), MIN_HOURS),
              "\n".join(sorted(lines)))
    try:
        with open(STATE_FILE, "w") as fh:
            fh.write(today + "\n")
    except (IOError, OSError):
        pass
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
| `MIN_HOURS` | `24` | How long a node must have been unavailable to be listed. |
| `MAIL_TO` | `hpc-admins@example.org` | Recipient. |
| `SENDMAIL` | `/usr/sbin/sendmail` | Path to the sendmail binary on the server host. |
| `STATE_FILE` | `/var/spool/pbs/site/down_nodes_digest.state` | Remembers the day the last digest was sent. |

## Install

```
qmgr -c "create hook report_long_down_nodes"
qmgr -c "set hook report_long_down_nodes event = periodic"
qmgr -c "set hook report_long_down_nodes freq = 3600"
qmgr -c "set hook report_long_down_nodes alarm = 120"
qmgr -c "import hook report_long_down_nodes application/x-python default report-long-down-nodes.py"
qmgr -c "set hook report_long_down_nodes enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- last_state_change_time is present in recent PBS versions; where it is missing every down node is listed with an unknown age.

{% endraw %}
