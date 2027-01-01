---
layout: script
title: "Restrict PBS job mail to approved domains"
seo_title: "Restrict PBS job mail to approved domains"
description: "PBS queuejob and modifyjob hook that rejects qsub -M addresses outside an allowed list of mail domains, so the cluster cannot be used to spam."
summary: "qsub -M accepts any address, which turns a job array with mail enabled into a way to flood an external mailbox from your mail relay. This hook limits recipients to your own domains."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "PBS queuejob and modifyjob hook"
code_language: python
filename: "restrict-mail-domains.py"
download: /assets/pbs-hooks/restrict-mail-domains.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qsub -M restrict", "pbs job mail domain", "pbs mail spam array", "pbs mail_users hook"]
related:
  - { slug: default-mail-address, title: "Set a deliverable mail address on PBS jobs" }
  - { slug: strip-subjob-mail-for-arrays, title: "Stop per-subjob mail from large PBS job arrays" }
  - { slug: sanitize-job-name, title: "Enforce a naming pattern for PBS jobs" }
  - { slug: restrict-job-shell, title: "Restrict the shells PBS jobs may request" }
  - { slug: validate-container-image, title: "Restrict PBS container jobs to approved registries" }
---
{% raw %}
## What it does

- Splits Mail_Users into addresses.
- Accepts bare user names (delivered locally) when ALLOW_LOCAL is True.
- Rejects any address whose domain is not in ALLOWED_DOMAINS, and lists with more than MAX_RECIPIENTS entries.

## The script

[Download restrict-mail-domains.py](/assets/pbs-hooks/restrict-mail-domains.py){: .download-link} 54 lines, Python 3.

```python
# restrict-mail-domains.py - Restrict PBS job mail to approved domains
#
# qsub -M accepts any address, which turns a job array with mail enabled into
# a way to flood an external mailbox from your mail relay. This hook limits
# recipients to your own domains.
#
# Hook event: queuejob,modifyjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Mail domains jobs may send to (subdomains are included).
ALLOWED_DOMAINS = ['example.org']
# Accept addresses without a domain.
ALLOW_LOCAL = True
# Most addresses per job.
MAX_RECIPIENTS = 3
# ------------------------------------------------------------ END CONFIG


def _is_system(e):
    # The server, scheduler and MoM also trigger this event; never block them.
    return e.requestor in ("PBS_Server", "Scheduler", "pbs_mom")


def main(e):
    if _is_system(e) or not e.job.Mail_Users:
        e.accept()
    addrs = [a.strip() for a in str(e.job.Mail_Users).split(",") if a.strip()]
    if len(addrs) > MAX_RECIPIENTS:
        e.reject("Too many mail recipients (%d, limit %d)." % (len(addrs), MAX_RECIPIENTS))
    for addr in addrs:
        if "@" not in addr:
            if ALLOW_LOCAL:
                continue
            e.reject("Mail address '%s' has no domain." % addr)
        domain = addr.rsplit("@", 1)[1].lower()
        if not any(domain == d or domain.endswith("." + d) for d in ALLOWED_DOMAINS):
            e.reject("Job mail to '%s' is not allowed; use an address at %s."
                     % (addr, " or ".join(ALLOWED_DOMAINS)))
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
| `ALLOWED_DOMAINS` | `['example.org']` | Mail domains jobs may send to (subdomains are included). |
| `ALLOW_LOCAL` | `True` | Accept addresses without a domain. |
| `MAX_RECIPIENTS` | `3` | Most addresses per job. |

## Install

```
qmgr -c "create hook restrict_mail_domains"
qmgr -c "set hook restrict_mail_domains event = \"queuejob,modifyjob\""
qmgr -c "import hook restrict_mail_domains application/x-python default restrict-mail-domains.py"
qmgr -c "set hook restrict_mail_domains enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
