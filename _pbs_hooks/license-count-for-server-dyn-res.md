---
layout: script
title: "Report free FlexLM licenses to the PBS scheduler"
seo_title: "Report free FlexLM licenses to the PBS scheduler"
description: "PBS admin utility in Python for server_dyn_res: runs lmutil lmstat for one feature and prints the number of free seats for the PBS scheduler to read."
summary: "The PBS scheduler can query a script each cycle for the current value of a resource. This one asks the FlexLM server how many seats of a feature are free and prints that number, minus an optional reserve for users outside PBS."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: licenses
category_title: "Licenses"
kind_label: "PBS admin utility"
code_language: python
filename: "license-count-for-server-dyn-res.py"
download: /assets/pbs-hooks/license-count-for-server-dyn-res.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs server_dyn_res license", "pbs flexlm lmstat script", "pbs dynamic license resource", "pbs sched_config server_dyn_res example"]
related:
  - { slug: require-license-request, title: "Add missing license requests to PBS jobs" }
  - { slug: summarize-offline-nodes, title: "Summarize offline and down PBS nodes with reasons" }
  - { slug: core-hours-by-account, title: "Report PBS core-hours by account from accounting logs" }
  - { slug: publish-scratch-free-space, title: "Publish free local scratch space as a PBS resource" }
---
{% raw %}
## What it does

- Runs lmutil lmstat -f FEATURE against the configured license server.
- Parses the issued and in-use totals from the 'Users of' line.
- Prints free seats minus RESERVE, never below zero; prints 0 if the license server cannot be reached.

## The script

[Download license-count-for-server-dyn-res.py](/assets/pbs-hooks/license-count-for-server-dyn-res.py){: .download-link} 46 lines, Python 3.

```python
#!/usr/bin/env python3
# license-count-for-server-dyn-res.py - Report free FlexLM licenses to the PBS scheduler
#
# The PBS scheduler can query a script each cycle for the current value of a
# resource. This one asks the FlexLM server how many seats of a feature are
# free and prints that number, minus an optional reserve for users outside
# PBS.
#
# Kind: admin utility (run from the command line, not a hook).
# Not tested against a live PBS server; tested with fixture input only.

import re
import subprocess
import sys

# ---------------------------------------------------------------- CONFIG
# Path to lmutil.
LMUTIL = '/opt/flexlm/bin/lmutil'
# port@host of the license server.
LICENSE_SERVER = '27000@licserver'
# Seats to keep back for interactive users outside PBS.
RESERVE = 0
# Seconds to wait for lmutil.
TIMEOUT = 10
# ------------------------------------------------------------ END CONFIG


def free_seats(feature):
    try:
        out = subprocess.run([LMUTIL, "lmstat", "-c", LICENSE_SERVER, "-f", feature],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=TIMEOUT, universal_newlines=True).stdout
    except Exception:
        return 0
    m = re.search(r"Users of %s:\s+\(Total of (\d+) licenses? issued;\s+"
                  r"Total of (\d+) licenses? in use\)" % re.escape(feature), out)
    if not m:
        return 0
    return max(int(m.group(1)) - int(m.group(2)) - RESERVE, 0)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.stderr.write("usage: %s FEATURE\n" % sys.argv[0])
        sys.exit(2)
    print(free_seats(sys.argv[1]))
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LMUTIL` | `/opt/flexlm/bin/lmutil` | Path to lmutil. |
| `LICENSE_SERVER` | `27000@licserver` | port@host of the license server. |
| `RESERVE` | `0` | Seats to keep back for interactive users outside PBS. |
| `TIMEOUT` | `10` | Seconds to wait for lmutil. |

## Install

```
cp license-count-for-server-dyn-res.py /var/spool/pbs/site/lic_count.py
chmod 755 /var/spool/pbs/site/lic_count.py
qmgr -c "create resource lic_solver type=long"
# $PBS_HOME/sched_priv/sched_config: add lic_solver to the "resources:" line, then
server_dyn_res: "lic_solver !/var/spool/pbs/site/lic_count.py solver"
# make the scheduler re-read its configuration
kill -HUP $(cat /var/spool/pbs/sched_priv/sched.lock)
```

## How it was checked

Not run against a live PBS server. python3 -m py_compile and 4 command-line cases with PBS commands or input files replaced by fixtures.

## Things to know

- The scheduler runs this script every cycle and waits for it. Keep TIMEOUT short, or cache the result in a file refreshed by cron.
- Seats taken between the query and job start are not seen; expect an occasional job to start without a license.

{% endraw %}
