---
layout: script
title: "Report PBS core-hours by account from accounting logs"
seo_title: "Report PBS core-hours by account from accounting logs"
description: "PBS admin utility in Python that parses end-of-job records in the accounting logs and totals core-hours and job counts per account, project or user."
summary: "The accounting directory has one file per day of semicolon and key=value records. This tool reads the E records from the files you name and prints usage totals by the field you choose."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: admin-utilities
category_title: "Admin utilities"
kind_label: "PBS admin utility"
code_language: python
filename: "core-hours-by-account.py"
download: /assets/pbs-hooks/core-hours-by-account.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs accounting log parse", "pbs core hours report", "pbs usage by account", "pbs accounting E record python"]
related:
  - { slug: walltime-accuracy-by-user, title: "Report how well PBS users estimate walltime" }
  - { slug: pending-reasons-summary, title: "Summarize why PBS jobs are waiting" }
  - { slug: summarize-offline-nodes, title: "Summarize offline and down PBS nodes with reasons" }
  - { slug: update-allocation-ledger, title: "Deduct used core-hours from a ledger when PBS jobs end" }
---
{% raw %}
## What it does

- Reads the accounting files given on the command line and keeps E (job end) records.
- Splits each record into key=value pairs, honoring quoted values.
- Adds ncpus times used walltime to the chosen group and prints a table sorted by core-hours.

## The script

[Download core-hours-by-account.py](/assets/pbs-hooks/core-hours-by-account.py){: .download-link} 70 lines, Python 3.

```python
#!/usr/bin/env python3
# core-hours-by-account.py - Report PBS core-hours by account from accounting logs
#
# The accounting directory has one file per day of semicolon and key=value
# records. This tool reads the E records from the files you name and prints
# usage totals by the field you choose.
#
# Kind: admin utility (run from the command line, not a hook).
# Not tested against a live PBS server; tested with fixture input only.

import re
import sys

# ---------------------------------------------------------------- CONFIG
# Default grouping field: account, project, user, group or queue.
GROUP_BY = 'account'
# Label for records without the grouping field.
UNKNOWN = '(none)'
# ------------------------------------------------------------ END CONFIG


PAIR = re.compile(r'(\S+?)=("(?:[^"\\]|\\.)*"|\S*)')


def seconds(hms):
    parts = [int(p) for p in hms.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def main(argv):
    args = argv[1:]
    group_by = GROUP_BY
    if len(args) >= 2 and args[0] == "--by":
        group_by, args = args[1], args[2:]
    if not args:
        sys.stderr.write("usage: %s [--by account|project|user|group|queue] "
                         "ACCOUNTING_FILE...\n" % argv[0])
        return 2
    totals = {}
    for path in args:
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
                try:
                    ncpus = int(rec.get("Resource_List.ncpus", 1))
                    used = seconds(rec.get("resources_used.walltime", "0"))
                except ValueError:
                    continue
                key = rec.get(group_by) or UNKNOWN
                entry = totals.setdefault(key, [0, 0.0])
                entry[0] += 1
                entry[1] += ncpus * used / 3600.0
    print("%-24s %8s %14s" % (group_by, "jobs", "core-hours"))
    for key, (jobs, hours) in sorted(totals.items(), key=lambda kv: -kv[1][1]):
        print("%-24s %8d %14.1f" % (key, jobs, hours))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `GROUP_BY` | `account` | Default grouping field: account, project, user, group or queue. |
| `UNKNOWN` | `(none)` | Label for records without the grouping field. |

## Install

```
cp core-hours-by-account.py /usr/local/sbin/pbs-core-hours
chmod 755 /usr/local/sbin/pbs-core-hours
# accounting files live in $PBS_HOME/server_priv/accounting, one per day (YYYYMMDD)
pbs-core-hours /var/spool/pbs/server_priv/accounting/202701*
pbs-core-hours --by user /var/spool/pbs/server_priv/accounting/20270101
```

## How it was checked

Not run against a live PBS server. python3 -m py_compile and 4 command-line cases with PBS commands or input files replaced by fixtures.

## Things to know

- Jobs that ran across a requeue produce R records as well as a final E record; only the last run's walltime is in the E record.
- Core-hours here are cores held times elapsed time, not CPU time used.

{% endraw %}
