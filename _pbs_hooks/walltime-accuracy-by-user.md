---
layout: script
title: "Report how well PBS users estimate walltime"
seo_title: "Report how well PBS users estimate walltime"
description: "PBS admin utility in Python that compares requested and used walltime in accounting E records and ranks users by how much time they over-request."
summary: "Backfill works only as well as walltime requests are accurate, and a few users who always ask for the maximum can spoil it for everyone. This tool shows who they are, with the numbers to start a conversation."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: admin-utilities
category_title: "Admin utilities"
kind_label: "PBS admin utility"
code_language: python
filename: "walltime-accuracy-by-user.py"
download: /assets/pbs-hooks/walltime-accuracy-by-user.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs walltime accuracy", "pbs users overestimate walltime", "pbs backfill efficiency report", "pbs requested vs used walltime"]
related:
  - { slug: core-hours-by-account, title: "Report PBS core-hours by account from accounting logs" }
  - { slug: pending-reasons-summary, title: "Summarize why PBS jobs are waiting" }
  - { slug: append-usage-summary-to-job-output, title: "Append a resource usage summary to PBS job output" }
  - { slug: summarize-offline-nodes, title: "Summarize offline and down PBS nodes with reasons" }
  - { slug: restrict-qalter-walltime-increase, title: "Stop users extending PBS walltime with qalter" }
---
{% raw %}
## What it does

- Reads E records from the accounting files given on the command line.
- For each job with both values, computes used walltime divided by requested walltime.
- Prints per user the job count, median accuracy and the requested-but-unused core-hours, sorted by the latter.

## The script

[Download walltime-accuracy-by-user.py](/assets/pbs-hooks/walltime-accuracy-by-user.py){: .download-link} 72 lines, Python 3.

```python
#!/usr/bin/env python3
# walltime-accuracy-by-user.py - Report how well PBS users estimate walltime
#
# Backfill works only as well as walltime requests are accurate, and a few
# users who always ask for the maximum can spoil it for everyone. This tool
# shows who they are, with the numbers to start a conversation.
#
# Kind: admin utility (run from the command line, not a hook).
# Not tested against a live PBS server; tested with fixture input only.

import re
import sys

# ---------------------------------------------------------------- CONFIG
# Users with fewer finished jobs are not listed.
MIN_JOBS = 5
# Ignore jobs with a non-zero exit status, which often stop early.
SUCCESS_ONLY = True
# ------------------------------------------------------------ END CONFIG


PAIR = re.compile(r'(\S+?)=("(?:[^"\\]|\\.)*"|\S*)')


def seconds(hms):
    parts = [int(p) for p in hms.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def main(argv):
    if len(argv) < 2:
        sys.stderr.write("usage: %s ACCOUNTING_FILE...\n" % argv[0])
        return 2
    users = {}
    for path in argv[1:]:
        try:
            fh = open(path, errors="replace")
        except (IOError, OSError) as exc:
            sys.stderr.write("skipping %s: %s\n" % (path, exc))
            continue
        with fh:
            for line in fh:
                fields = line.rstrip("\n").split(";", 3)
                if len(fields) < 4 or fields[1] != "E":
                    continue
                rec = dict((k, v.strip('"')) for k, v in PAIR.findall(fields[3]))
                if SUCCESS_ONLY and rec.get("Exit_status", "0") != "0":
                    continue
                try:
                    asked = seconds(rec["Resource_List.walltime"])
                    used = seconds(rec["resources_used.walltime"])
                    ncpus = int(rec.get("Resource_List.ncpus", 1))
                except (KeyError, ValueError):
                    continue
                if asked <= 0:
                    continue
                entry = users.setdefault(rec.get("user", "?"), [[], 0.0])
                entry[0].append(min(used / float(asked), 1.0))
                entry[1] += ncpus * max(asked - used, 0) / 3600.0
    print("%-16s %6s %10s %18s" % ("user", "jobs", "median", "unused core-hours"))
    rows = [(u, v) for u, v in users.items() if len(v[0]) >= MIN_JOBS]
    for user, (ratios, wasted) in sorted(rows, key=lambda kv: -kv[1][1]):
        ratios.sort()
        median = ratios[len(ratios) // 2]
        print("%-16s %6d %9.0f%% %18.1f" % (user, len(ratios), 100 * median, wasted))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MIN_JOBS` | `5` | Users with fewer finished jobs are not listed. |
| `SUCCESS_ONLY` | `True` | Ignore jobs with a non-zero exit status, which often stop early. |

## Install

```
cp walltime-accuracy-by-user.py /usr/local/sbin/pbs-walltime-accuracy
chmod 755 /usr/local/sbin/pbs-walltime-accuracy
pbs-walltime-accuracy /var/spool/pbs/server_priv/accounting/202701*
```

## How it was checked

Not run against a live PBS server. python3 -m py_compile and 3 command-line cases with PBS commands or input files replaced by fixtures.

## Things to know

- Shrink-to-fit jobs and jobs whose walltime was altered after submission show the final value, not what the user first asked for.

{% endraw %}
