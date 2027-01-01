---
layout: script
title: "Record the CPU energy used by each PBS job"
seo_title: "Record the CPU energy used by each PBS job"
description: "PBS execjob_begin and execjob_epilogue hook that reads RAPL energy counters at job start and end and logs the joules each node spent on the job."
summary: "Energy per job is the basis for any efficiency report or energy-aware charging, and on Intel and AMD nodes the CPU packages already count it. This hook takes the counter difference over the job's life on each node."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: energy-power
category_title: "Energy and power"
kind_label: "PBS execjob_begin and execjob_epilogue hook"
code_language: python
filename: "record-job-energy.py"
download: /assets/pbs-hooks/record-job-energy.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs job energy consumption", "pbs rapl hook", "pbs resources_used.energy", "pbs energy accounting per job"]
related:
  - { slug: publish-node-power-draw, title: "Publish each PBS node's power draw as a resource" }
  - { slug: set-cpu-governor-for-jobs, title: "Switch the CPU governor when PBS jobs start and end" }
  - { slug: append-usage-summary-to-job-output, title: "Append a resource usage summary to PBS job output" }
  - { slug: guard-cluster-power-cap, title: "Delay large PBS jobs while the cluster is near its power cap" }
  - { slug: update-allocation-ledger, title: "Deduct used core-hours from a ledger when PBS jobs end" }
---
{% raw %}
## What it does

- At job begin, stores the sum of the RAPL package counters in a per-job state file.
- At the epilogue, reads the counters again and computes the difference, correcting for counter wrap.
- Logs the joules against the job and, on whole-node queues, sets resources_used.energy in kWh on the primary host.

## The script

[Download record-job-energy.py](/assets/pbs-hooks/record-job-energy.py){: .download-link} 87 lines, Python 3.

```python
# record-job-energy.py - Record the CPU energy used by each PBS job
#
# Energy per job is the basis for any efficiency report or energy-aware
# charging, and on Intel and AMD nodes the CPU packages already count it. This
# hook takes the counter difference over the job's life on each node.
#
# Hook event: execjob_begin,execjob_epilogue
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import glob
import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Package energy counters (microjoules).
RAPL_GLOB = '/sys/class/powercap/intel-rapl:[0-9]*/energy_uj'
# Counter ranges, used to correct wrap-around.
RAPL_MAX_GLOB = '/sys/class/powercap/intel-rapl:[0-9]*/max_energy_range_uj'
# Where the start readings are kept.
STATE_DIR = '/var/spool/pbs/mom_priv/energy'
# Queues where the node's energy is attributed to the job in
# resources_used.energy.
SET_ENERGY_QUEUES = ['wholenode', 'mpi']
# ------------------------------------------------------------ END CONFIG


def _rapl_joules():
    """Sum of the package energy counters in joules, or None without RAPL."""
    total, found = 0.0, False
    for path in glob.glob(RAPL_GLOB):
        try:
            with open(path) as fh:
                total += int(fh.read().strip()) / 1e6
            found = True
        except (IOError, OSError, ValueError):
            pass
    return total if found else None


def main(e):
    job = e.job
    jid = str(job.id)
    state = os.path.join(STATE_DIR, jid)
    now = _rapl_joules()
    if now is None:
        e.accept()  # no RAPL on this node
    if e.type == pbs.EXECJOB_BEGIN:
        if not os.path.isdir(STATE_DIR):
            os.makedirs(STATE_DIR, 0o700)
        with open(state, "w") as fh:
            fh.write("%r\n" % now)
        e.accept()
    try:
        with open(state) as fh:
            start = float(fh.read().strip())
        os.unlink(state)
    except (IOError, OSError, ValueError):
        e.accept()
    joules = now - start
    if joules < 0:
        # one or more counters wrapped; add the total range once
        span = 0.0
        for path in glob.glob(RAPL_MAX_GLOB):
            try:
                with open(path) as fh:
                    span += int(fh.read().strip()) / 1e6
            except (IOError, OSError, ValueError):
                pass
        joules += span
    pbs.logjobmsg(jid, "%s: %.0f J CPU package energy on %s"
                  % (e.hook_name, joules, pbs.get_local_nodename()))
    queue = str(job.queue) if job.queue else ""
    if queue in SET_ENERGY_QUEUES and job.in_ms_mom():
        job.resources_used["energy"] = joules / 3.6e6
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
| `RAPL_GLOB` | `/sys/class/powercap/intel-rapl:[0-9]*/energy_uj` | Package energy counters (microjoules). |
| `RAPL_MAX_GLOB` | `/sys/class/powercap/intel-rapl:[0-9]*/max_energy_range_uj` | Counter ranges, used to correct wrap-around. |
| `STATE_DIR` | `/var/spool/pbs/mom_priv/energy` | Where the start readings are kept. |
| `SET_ENERGY_QUEUES` | `['wholenode', 'mpi']` | Queues where the node's energy is attributed to the job in resources_used.energy. |

## Install

```
qmgr -c "create hook record_job_energy"
qmgr -c "set hook record_job_energy event = \"execjob_begin,execjob_epilogue\""
qmgr -c "import hook record_job_energy application/x-python default record-job-energy.py"
qmgr -c "set hook record_job_energy enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 4 cases against a mock pbs module that enforces the per-event rules.

## Things to know

- RAPL covers CPU packages (and DRAM on some servers), not GPUs, fans or power supply losses; treat it as a lower bound.
- Only the primary host sets resources_used.energy here, so for multi-node jobs add up the per-node log lines instead. Confirm how your version merges energy values from sister nodes before charging on it.
- A counter that wraps more than once during a very long job is undercounted.

{% endraw %}
