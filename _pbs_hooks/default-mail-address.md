---
layout: script
title: "Set a deliverable mail address on PBS jobs"
seo_title: "Set a deliverable mail address on PBS jobs"
description: "PBS queuejob hook that sets Mail_Users to user@your-domain when a job asks for mail without -M, instead of the undeliverable user@submit-host."
summary: "When a job requests mail but gives no address, PBS sends to the job owner at the submission host, which usually bounces on a cluster. This hook fills in an address that works."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "PBS queuejob hook"
code_language: python
filename: "default-mail-address.py"
download: /assets/pbs-hooks/default-mail-address.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job mail bounces", "pbs default mail address", "pbs mail_users default", "pbs qsub -m no -M"]
related:
  - { slug: restrict-mail-domains, title: "Restrict PBS job mail to approved domains" }
  - { slug: strip-subjob-mail-for-arrays, title: "Stop per-subjob mail from large PBS job arrays" }
  - { slug: default-project-from-group, title: "Set the PBS project from the user's Unix group" }
  - { slug: restrict-job-shell, title: "Restrict the shells PBS jobs may request" }
  - { slug: mail-admin-on-abnormal-job-exit, title: "Mail admins when PBS jobs end with system-level errors" }
---
{% raw %}
## What it does

- Acts only when Mail_Points requests mail and Mail_Users is empty.
- Builds the address from the requestor name and MAIL_DOMAIN, or looks it up in an optional alias file.
- Sets Mail_Users on the job.

## The script

[Download default-mail-address.py](/assets/pbs-hooks/default-mail-address.py){: .download-link} 48 lines, Python 3.

```python
# default-mail-address.py - Set a deliverable mail address on PBS jobs
#
# When a job requests mail but gives no address, PBS sends to the job owner at
# the submission host, which usually bounces on a cluster. This hook fills in
# an address that works.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Domain appended to the user name.
MAIL_DOMAIN = 'example.org'
# Optional file of 'user address' lines that overrides the domain rule.
ALIAS_FILE = ''
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    points = str(job.Mail_Points) if job.Mail_Points else ""
    if not points or points == "n" or job.Mail_Users:
        e.accept()
    addr = "%s@%s" % (e.requestor, MAIL_DOMAIN)
    if ALIAS_FILE:
        try:
            with open(ALIAS_FILE) as fh:
                for line in fh:
                    parts = line.split()
                    if len(parts) == 2 and parts[0] == e.requestor:
                        addr = parts[1]
        except (IOError, OSError):
            pass
    job.Mail_Users = addr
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
| `MAIL_DOMAIN` | `example.org` | Domain appended to the user name. |
| `ALIAS_FILE` | `` | Optional file of 'user address' lines that overrides the domain rule. |

## Install

```
qmgr -c "create hook default_mail_address"
qmgr -c "set hook default_mail_address event = queuejob"
qmgr -c "import hook default_mail_address application/x-python default default-mail-address.py"
qmgr -c "set hook default_mail_address enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- PBS sends mail on job abort by default even when the user asked for none; this hook only fills the address when Mail_Points is set explicitly.

{% endraw %}
