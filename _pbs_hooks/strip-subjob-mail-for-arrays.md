---
layout: script
title: "Stop per-subjob mail from large PBS job arrays"
seo_title: "Stop per-subjob mail from large PBS job arrays"
description: "PBS queuejob hook that removes the j mail option from job arrays above a size, so a 10,000 element array does not send 20,000 emails."
summary: "With -m bej every subjob of an array sends its own begin and end mail. On a large array that floods the mail relay and gets the cluster's sender address blocklisted."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "PBS queuejob hook"
code_language: python
filename: "strip-subjob-mail-for-arrays.py"
download: /assets/pbs-hooks/strip-subjob-mail-for-arrays.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job array email flood", "pbs -m j subjobs mail", "pbs mail_points array", "pbs too many emails"]
related:
  - { slug: restrict-mail-domains, title: "Restrict PBS job mail to approved domains" }
  - { slug: default-mail-address, title: "Set a deliverable mail address on PBS jobs" }
  - { slug: cap-array-size, title: "Cap the size of PBS job arrays" }
  - { slug: restrict-job-shell, title: "Restrict the shells PBS jobs may request" }
  - { slug: default-array-run-limit, title: "Give large PBS job arrays a default concurrency limit" }
---
{% raw %}
## What it does

- Ignores jobs that are not arrays and arrays whose Mail_Points has no j.
- Counts the subjobs from the -J range.
- For arrays above MAX_SUBJOBS_WITH_MAIL, rewrites Mail_Points without the j flag so only the array itself sends mail.

## The script

[Download strip-subjob-mail-for-arrays.py](/assets/pbs-hooks/strip-subjob-mail-for-arrays.py){: .download-link} 45 lines, Python 3.

```python
# strip-subjob-mail-for-arrays.py - Stop per-subjob mail from large PBS job arrays
#
# With -m bej every subjob of an array sends its own begin and end mail. On a
# large array that floods the mail relay and gets the cluster's sender address
# blocklisted.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Largest array that may send mail for each subjob.
MAX_SUBJOBS_WITH_MAIL = 20
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    points = str(job.Mail_Points) if job.Mail_Points else ""
    spec = str(job.array_indices_submitted) if job.array_indices_submitted else ""
    if not spec or "j" not in points:
        e.accept()
    m = re.match(r"^(\d+)-(\d+)(?::(\d+))?", spec)
    count = 1
    if m:
        count = (int(m.group(2)) - int(m.group(1))) // int(m.group(3) or 1) + 1
    if count > MAX_SUBJOBS_WITH_MAIL:
        job.Mail_Points = points.replace("j", "") or "n"
        pbs.logmsg(pbs.LOG_DEBUG, "%s: removed per-subjob mail from %d-element "
                   "array of %s" % (e.hook_name, count, e.requestor))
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
| `MAX_SUBJOBS_WITH_MAIL` | `20` | Largest array that may send mail for each subjob. |

## Install

```
qmgr -c "create hook strip_subjob_mail_for_arrays"
qmgr -c "set hook strip_subjob_mail_for_arrays event = queuejob"
qmgr -c "import hook strip_subjob_mail_for_arrays application/x-python default strip-subjob-mail-for-arrays.py"
qmgr -c "set hook strip_subjob_mail_for_arrays enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- The j mail option for subjobs exists in PBS Professional 18 and later and in OpenPBS; on older versions there is nothing to strip.

{% endraw %}
