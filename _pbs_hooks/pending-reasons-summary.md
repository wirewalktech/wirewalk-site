---
layout: script
title: "Summarize why PBS jobs are waiting"
seo_title: "Summarize why PBS jobs are waiting"
description: "PBS admin utility in Python that reads qstat JSON output and counts queued jobs by scheduler comment, showing the main reasons work is not starting."
summary: "With thousands of queued jobs, reading comments one job at a time does not show the pattern. This tool collapses the scheduler's comments into a ranked list of reasons with job and core counts."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: admin-utilities
category_title: "Admin utilities"
kind_label: "PBS admin utility"
code_language: python
filename: "pending-reasons-summary.py"
download: /assets/pbs-hooks/pending-reasons-summary.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs why is my job not running", "pbs queued jobs reasons", "qstat json comment summary", "pbs pending reason report"]
related:
  - { slug: summarize-offline-nodes, title: "Summarize offline and down PBS nodes with reasons" }
  - { slug: core-hours-by-account, title: "Report PBS core-hours by account from accounting logs" }
  - { slug: walltime-accuracy-by-user, title: "Report how well PBS users estimate walltime" }
---
{% raw %}
## What it does

- Runs qstat -f -F json, or reads the same JSON from a file given as argument.
- Takes jobs in state Q and normalizes their comment by replacing numbers with N.
- Prints each distinct reason with the number of jobs, the cores requested and an example job ID.

## The script

[Download pending-reasons-summary.py](/assets/pbs-hooks/pending-reasons-summary.py){: .download-link} 59 lines, Python 3.

```python
#!/usr/bin/env python3
# pending-reasons-summary.py - Summarize why PBS jobs are waiting
#
# With thousands of queued jobs, reading comments one job at a time does not
# show the pattern. This tool collapses the scheduler's comments into a ranked
# list of reasons with job and core counts.
#
# Kind: admin utility (run from the command line, not a hook).
# Not tested against a live PBS server; tested with fixture input only.

import json
import re
import subprocess
import sys

# ---------------------------------------------------------------- CONFIG
# Path to qstat.
QSTAT = '/opt/pbs/bin/qstat'
# Number of reasons to print.
TOP = 15
# ------------------------------------------------------------ END CONFIG


def load(argv):
    if len(argv) > 1:
        with open(argv[1]) as fh:
            return json.load(fh)
    out = subprocess.run([QSTAT, "-f", "-F", "json"], stdout=subprocess.PIPE,
                         universal_newlines=True, timeout=300).stdout
    return json.loads(out)


def main(argv):
    try:
        data = load(argv)
    except Exception as exc:
        sys.stderr.write("cannot read job data: %s\n" % exc)
        return 1
    reasons = {}
    for jid, job in data.get("Jobs", {}).items():
        if job.get("job_state") != "Q":
            continue
        comment = re.sub(r"\d+", "N", str(job.get("comment", "(no comment yet)")))
        ncpus = int(job.get("Resource_List", {}).get("ncpus", 0) or 0)
        entry = reasons.setdefault(comment, [0, 0, jid])
        entry[0] += 1
        entry[1] += ncpus
    if not reasons:
        print("no queued jobs")
        return 0
    print("%6s %8s  %-18s %s" % ("jobs", "cores", "example", "reason"))
    ranked = sorted(reasons.items(), key=lambda kv: -kv[1][0])[:TOP]
    for comment, (count, cores, example) in ranked:
        print("%6d %8d  %-18s %s" % (count, cores, example, comment))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `QSTAT` | `/opt/pbs/bin/qstat` | Path to qstat. |
| `TOP` | `15` | Number of reasons to print. |

## Install

```
cp pending-reasons-summary.py /usr/local/sbin/pbs-pending-reasons
chmod 755 /usr/local/sbin/pbs-pending-reasons
pbs-pending-reasons                 # live data from qstat
pbs-pending-reasons jobs.json       # or a saved "qstat -f -F json" dump
```

## How it was checked

Not run against a live PBS server. python3 -m py_compile and 3 command-line cases with PBS commands or input files replaced by fixtures.

## Things to know

- The comment is the scheduler's last word on a job and may be a cycle old.
- On very large queues qstat -f -F json produces a lot of output; run it against a saved dump during busy periods.

{% endraw %}
