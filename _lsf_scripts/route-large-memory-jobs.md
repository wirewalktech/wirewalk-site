---
layout: script
title: "Route high-memory LSF jobs to the himem queue"
seo_title: "Route high-memory LSF jobs to the himem queue"
description: "LSF esub in Python that reads the rusage[mem=] value, sends jobs above standard host memory to the high-memory queue and keeps small jobs out of it."
summary: "Large-memory hosts are few, so they should run the jobs that fit nowhere else. This esub routes by the memory reservation: big jobs go to the himem queue and small ones are refused there."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "LSF esub"
code_language: python
filename: "route-large-memory-jobs.py"
download: /assets/lsf-scripts/route-large-memory-jobs.py
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf himem queue", "lsf route by memory", "lsf large memory hosts policy", "lsf rusage mem parse"]
related:
  - { slug: cap-memory-limit, title: "Reject LSF memory limits larger than any host" }
  - { slug: route-by-run-limit, title: "Route LSF jobs to short, normal or long queues by run limit" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route LSF jobs that request GPUs to the GPU queue" }
  - { slug: route-interactive-jobs, title: "Route interactive LSF jobs to the interactive queue" }
  - { slug: cap-run-limit-by-queue, title: "Cap the LSF run limit per queue with a clear message" }
---
{% raw %}
## What it does

- Extracts the mem value from the rusage section and converts units such as GB to megabytes.
- Routes jobs above STANDARD_HOST_MB to HIMEM_QUEUE when no queue was named, and rejects them in other queues.
- Rejects jobs that name HIMEM_QUEUE but reserve less than the threshold.

## The script

[Download route-large-memory-jobs.py](/assets/lsf-scripts/route-large-memory-jobs.py){: .download-link} 95 lines, Python 3.

```python
#!/usr/bin/env python3
# route-large-memory-jobs.py - Route high-memory LSF jobs to the himem queue
#
# Large-memory hosts are few, so they should run the jobs that fit nowhere
# else. This esub routes by the memory reservation: big jobs go to the himem
# queue and small ones are refused there.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

import os
import re
import sys

# ---------------------------------------------------------------- CONFIG
# Usable memory of a standard host in MB.
STANDARD_HOST_MB = 256000
# Queue that serves the large-memory hosts.
HIMEM_QUEUE = 'himem'
# Unit of a bare number in rusage[mem=] on your cluster: KB, MB or GB.
DEFAULT_UNIT = 'MB'
# Reject jobs in the himem queue that would fit a standard host.
BLOCK_SMALL_IN_HIMEM = True
# ------------------------------------------------------------ END CONFIG


def read_parms():
    """Parse $LSB_SUB_PARM_FILE (option_name=value lines) into a dict."""
    parms = {}
    path = os.environ.get("LSB_SUB_PARM_FILE", "")
    if path and os.path.isfile(path):
        with open(path) as fh:
            for line in fh:
                if "=" not in line:
                    continue
                key, val = line.rstrip("\n").split("=", 1)
                if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
                    val = val[1:-1]
                parms[key] = val
    return parms


def reject(msg):
    """Reject the job. An aborting esub must not write to the modify files."""
    sys.stderr.write(msg + "\n")
    sys.exit(int(os.environ.get("LSB_SUB_ABORT_VALUE", "97")))


def modify(name, value):
    """Change one bsub option for this job."""
    value = str(value)
    bare = value in ("Y", "N", "SUB_RESET") or value.isdigit()
    with open(os.environ["LSB_SUB_MODIFY_FILE"], "a") as fh:
        fh.write(('%s=%s\n' if bare else '%s="%s"\n') % (name, value))


def is_bmod(parms):
    """bmod and brestart pass only the options being changed."""
    return parms.get("LSB_SUB_MODIFY") == "Y" or parms.get("LSB_SUB_RESTART") == "Y"


UNITS = {"KB": 1.0 / 1024, "K": 1.0 / 1024, "MB": 1, "M": 1, "GB": 1024,
         "G": 1024, "TB": 1024 * 1024, "T": 1024 * 1024}


def mem_mb(resreq):
    m = re.search(r"rusage\[(?:[^\]]*[^a-z_])?mem\s*=\s*([0-9.]+)\s*([A-Za-z]*)",
                  resreq)
    if not m:
        return None
    unit = (m.group(2) or DEFAULT_UNIT).upper()
    return float(m.group(1)) * UNITS.get(unit, 1)


def main():
    parms = read_parms()
    if is_bmod(parms):
        return
    mem = mem_mb(parms.get("LSB_SUB_RES_REQ", ""))
    queue = parms.get("LSB_SUB_QUEUE", "")
    if mem is not None and mem > STANDARD_HOST_MB:
        if not queue:
            modify("LSB_SUB_QUEUE", HIMEM_QUEUE)
        elif queue != HIMEM_QUEUE:
            reject("A reservation of %.0f MB does not fit hosts of queue '%s'. "
                   "Use -q %s." % (mem, queue, HIMEM_QUEUE))
    elif queue == HIMEM_QUEUE and BLOCK_SMALL_IN_HIMEM:
        reject("Queue '%s' is for jobs above %d MB; this job reserves %s."
               % (HIMEM_QUEUE, STANDARD_HOST_MB,
                  "no memory" if mem is None else "%.0f MB" % mem))


if __name__ == "__main__":
    main()
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `STANDARD_HOST_MB` | `256000` | Usable memory of a standard host in MB. |
| `HIMEM_QUEUE` | `himem` | Queue that serves the large-memory hosts. |
| `DEFAULT_UNIT` | `MB` | Unit of a bare number in rusage[mem=] on your cluster: KB, MB or GB. |
| `BLOCK_SMALL_IN_HIMEM` | `True` | Reject jobs in the himem queue that would fit a standard host. |

## Install

```
cp route-large-memory-jobs.py $LSF_SERVERDIR/esub.memq
chmod 755 $LSF_SERVERDIR/esub.memq
# per job:        bsub -a memq ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="memq"
```

## How it was checked

Not run on a live LSF cluster. python3 -m py_compile, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- With per-task reservation the value is per slot; multiply by slots yourself or route on the -M limit instead.

{% endraw %}
