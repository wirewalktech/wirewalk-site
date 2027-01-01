---
layout: script
title: "Add a default memory reservation to LSF jobs"
seo_title: "Add a default memory reservation to LSF jobs"
description: "LSF esub in Python that adds rusage[mem=] sized per slot to jobs whose -R string reserves no memory, keeping any existing rusage and select sections."
summary: "Users who only think in cores submit jobs that reserve no memory, and LSF then packs them onto hosts as if they used none. This esub gives each such job a per-slot share of host memory."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "LSF esub"
code_language: python
filename: "default-memory-reservation.py"
download: /assets/lsf-scripts/default-memory-reservation.py
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf default memory reservation", "lsf rusage mem default esub", "lsf python esub example", "lsf modify resource requirement"]
related:
  - { slug: require-memory-request, title: "Require a memory request on every LSF job" }
  - { slug: cap-memory-limit, title: "Reject LSF memory limits larger than any host" }
  - { slug: default-run-limit-by-queue, title: "Set a default LSF run limit per queue" }
  - { slug: default-output-file, title: "Give LSF jobs an output file instead of mailing output" }
  - { slug: route-large-memory-jobs, title: "Route high-memory LSF jobs to the himem queue" }
---
{% raw %}
## What it does

- Parses the job's -R string and looks for mem= inside a rusage section.
- If there is none, computes slots times MB_PER_SLOT.
- Adds mem to the existing rusage section, or appends a new one, and writes the new string to the modify file.

## The script

[Download default-memory-reservation.py](/assets/lsf-scripts/default-memory-reservation.py){: .download-link} 75 lines, Python 3.

```python
#!/usr/bin/env python3
# default-memory-reservation.py - Add a default memory reservation to LSF jobs
#
# Users who only think in cores submit jobs that reserve no memory, and LSF
# then packs them onto hosts as if they used none. This esub gives each such
# job a per-slot share of host memory.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

import os
import re
import sys

# ---------------------------------------------------------------- CONFIG
# Memory to reserve per slot, in the unit rusage[mem=] uses on your cluster
# (MB unless LSF_UNIT_FOR_LIMITS says otherwise).
MB_PER_SLOT = 3800
# True if your lsb.params makes rusage[mem] a per-task amount; the value is
# then not multiplied by the slot count.
PER_SLOT_RESERVATION = False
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


def modify(name, value):
    """Change one bsub option for this job."""
    value = str(value)
    bare = value in ("Y", "N", "SUB_RESET") or value.isdigit()
    with open(os.environ["LSB_SUB_MODIFY_FILE"], "a") as fh:
        fh.write(('%s=%s\n' if bare else '%s="%s"\n') % (name, value))


def is_bmod(parms):
    """bmod and brestart pass only the options being changed."""
    return parms.get("LSB_SUB_MODIFY") == "Y" or parms.get("LSB_SUB_RESTART") == "Y"


def main():
    parms = read_parms()
    if is_bmod(parms):
        return
    resreq = parms.get("LSB_SUB_RES_REQ", "")
    if re.search(r"rusage\[([^\]]*[^a-z_])?mem\s*=", resreq):
        return
    if "||" in resreq or "{" in resreq:
        return  # alternative or compound strings: leave to the user
    slots = parms.get("LSB_SUB_NUM_PROCESSORS", "1")
    slots = int(slots) if slots.isdigit() else 1
    mem = MB_PER_SLOT if PER_SLOT_RESERVATION else MB_PER_SLOT * slots
    if "rusage[" in resreq:
        new = resreq.replace("rusage[", "rusage[mem=%d:" % mem, 1)
    else:
        new = (resreq + " " if resreq else "") + "rusage[mem=%d]" % mem
    modify("LSB_SUB_RES_REQ", new)


if __name__ == "__main__":
    main()
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MB_PER_SLOT` | `3800` | Memory to reserve per slot, in the unit rusage[mem=] uses on your cluster (MB unless LSF_UNIT_FOR_LIMITS says otherwise). |
| `PER_SLOT_RESERVATION` | `False` | True if your lsb.params makes rusage[mem] a per-task amount; the value is then not multiplied by the slot count. |

## Install

```
cp default-memory-reservation.py $LSF_SERVERDIR/esub.defmem
chmod 755 $LSF_SERVERDIR/esub.defmem
# per job:        bsub -a defmem ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="defmem"
```

## How it was checked

Not run on a live LSF cluster. python3 -m py_compile, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- Whether rusage[mem] is per job or per task depends on lsb.params; set PER_SLOT_RESERVATION to match or every parallel job is off by a factor of its slot count.
- A default rusage in the queue or application profile RES_REQ is the simpler route when one value fits all jobs there.

{% endraw %}
