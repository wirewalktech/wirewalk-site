---
layout: script
title: "Mail admins when PBS jobs end with system-level errors"
seo_title: "Mail admins when PBS jobs end with system-level errors"
description: "PBS jobobit hook that mails the admins when a job ends with a negative exit status, which PBS uses for its own failures, with a cap on mails per hour."
summary: "Negative exit statuses mean PBS itself could not start or finish the job: a failed prologue, a stage-in error, a MoM that went away. These point to node problems, and hearing about the first one beats finding a hundred failed jobs in the morning."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: audit-notify
category_title: "Accounting, audit and notifications"
kind_label: "PBS jobobit hook"
code_language: python
filename: "mail-admin-on-abnormal-job-exit.py"
download: /assets/pbs-hooks/mail-admin-on-abnormal-job-exit.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job exit status negative", "pbs notify admin job failure", "pbs jobobit mail", "pbs prologue failed alert"]
related:
  - { slug: write-job-end-record, title: "Write a JSON record when each PBS job ends" }
  - { slug: report-long-down-nodes, title: "Send a daily digest of PBS nodes that stay down" }
  - { slug: rerun-job-on-node-failure, title: "Requeue PBS jobs that exit with infrastructure error codes" }
  - { slug: log-queue-wait-at-run, title: "Log how long each PBS job waited before it ran" }
  - { slug: block-system-users, title: "Block root and system accounts from running PBS jobs" }
---
{% raw %}
## What it does

- Ignores jobs whose exit status is zero or positive.
- Counts mails already sent this hour in a small state file and stops at MAX_MAILS_PER_HOUR.
- Sends a short mail with job ID, owner, exit status and exec_host through sendmail.

## The script

[Download mail-admin-on-abnormal-job-exit.py](/assets/pbs-hooks/mail-admin-on-abnormal-job-exit.py){: .download-link} 78 lines, Python 3.

```python
# mail-admin-on-abnormal-job-exit.py - Mail admins when PBS jobs end with system-level errors
#
# Negative exit statuses mean PBS itself could not start or finish the job: a
# failed prologue, a stage-in error, a MoM that went away. These point to node
# problems, and hearing about the first one beats finding a hundred failed
# jobs in the morning.
#
# Hook event: jobobit
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import subprocess
import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Recipient.
MAIL_TO = 'hpc-admins@example.org'
# Path to the sendmail binary on the server host.
SENDMAIL = '/usr/sbin/sendmail'
# Upper bound on mails in any clock hour.
MAX_MAILS_PER_HOUR = 10
# Where the hourly counter is kept.
STATE_FILE = '/var/spool/pbs/site/abnormal_exit_mail.state'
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


def _allowed():
    hour = int(time.time() // 3600)
    count = 0
    try:
        with open(STATE_FILE) as fh:
            saved_hour, saved_count = fh.read().split()
            if int(saved_hour) == hour:
                count = int(saved_count)
    except (IOError, OSError, ValueError):
        pass
    if count >= MAX_MAILS_PER_HOUR:
        return False
    try:
        with open(STATE_FILE, "w") as fh:
            fh.write("%d %d\n" % (hour, count + 1))
    except (IOError, OSError):
        pass
    return True


def main(e):
    job = e.job
    if job.Exit_status is None or int(job.Exit_status) >= 0:
        e.accept()
    if _allowed():
        _mail("PBS job %s ended with status %s" % (job.id, job.Exit_status),
              "job: %s\nowner: %s\nqueue: %s\nexit status: %s\nexec_host: %s\n"
              % (job.id, job.Job_Owner, job.queue, job.Exit_status, job.exec_host))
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
| `MAIL_TO` | `hpc-admins@example.org` | Recipient. |
| `SENDMAIL` | `/usr/sbin/sendmail` | Path to the sendmail binary on the server host. |
| `MAX_MAILS_PER_HOUR` | `10` | Upper bound on mails in any clock hour. |
| `STATE_FILE` | `/var/spool/pbs/site/abnormal_exit_mail.state` | Where the hourly counter is kept. |

## Install

```
qmgr -c "create hook mail_admin_on_abnormal_job_exit"
qmgr -c "set hook mail_admin_on_abnormal_job_exit event = jobobit"
qmgr -c "import hook mail_admin_on_abnormal_job_exit application/x-python default mail-admin-on-abnormal-job-exit.py"
qmgr -c "set hook mail_admin_on_abnormal_job_exit enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The server waits for sendmail to return, up to 20 seconds. Point SENDMAIL at a local queueing MTA, not a remote relay.
- Needs the jobobit event (current OpenPBS).

{% endraw %}
