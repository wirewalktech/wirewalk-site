---
layout: script
title: "LSF job starter that runs scavenger jobs at low priority"
seo_title: "LSF job starter that runs scavenger jobs at low priority"
description: "LSF queue-level job starter for scavenger queues that runs the user's command under nice and idle I/O priority, so it yields to other work on the host."
summary: "Jobs in an opportunistic queue should not slow down the paying work they share a host with. Running them niced and in the idle I/O class lets them use spare cycles and disk time without competing."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: job-starters
category_title: "Job starters"
kind_label: "LSF job starter"
code_language: bash
filename: "low-priority-nice-starter.sh"
download: /assets/lsf-scripts/low-priority-nice-starter.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf nice jobs", "lsf scavenger queue low priority", "lsf ionice job starter", "lsf opportunistic jobs"]
related:
  - { slug: module-environment-starter, title: "LSF job starter that gives jobs a clean module environment" }
  - { slug: limit-core-and-umask-starter, title: "LSF job starter that sets umask and resource limits" }
  - { slug: require-rerunnable-in-preemptable-queue, title: "Require rerunnable jobs in a preemptable LSF queue" }
  - { slug: apptainer-job-starter, title: "LSF job starter that runs jobs inside an Apptainer image" }
---
{% raw %}
## What it does

- Builds a command prefix from nice and, when available, ionice.
- Runs the user's command under that prefix.
- Falls back to running the command unchanged if neither tool is present.

## The script

[Download low-priority-nice-starter.sh](/assets/lsf-scripts/low-priority-nice-starter.sh){: .download-link} 31 lines, Bash.

```bash
#!/bin/bash
# low-priority-nice-starter.sh - LSF job starter that runs scavenger jobs at low priority
#
# Jobs in an opportunistic queue should not slow down the paying work they
# share a host with. Running them niced and in the idle I/O class lets them
# use spare cycles and disk time without competing.
#
# Kind: LSF job starter
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# nice value for the job.
NICE_LEVEL=19
# ionice class: 3 is idle, 2 is best effort. Empty disables ionice.
IONICE_CLASS=3
# ------------------------------------------------------------ END CONFIG

prefix=""
if command -v nice > /dev/null 2>&1; then
    prefix="nice -n $NICE_LEVEL"
fi
if [ -n "$IONICE_CLASS" ] && command -v ionice > /dev/null 2>&1; then
    prefix="$prefix ionice -c $IONICE_CLASS"
fi
# shellcheck disable=SC2086
if [ $# -eq 1 ]; then
    exec $prefix /bin/sh -c "$1"
fi
# shellcheck disable=SC2086
exec $prefix "$@"
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `NICE_LEVEL` | `19` | nice value for the job. |
| `IONICE_CLASS` | `3` | ionice class: 3 is idle, 2 is best effort. Empty disables ionice. |

## Install

```
cp low-priority-nice-starter.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/low-priority-nice-starter.sh
# lsb.queues, inside the scavenger queue's Begin Queue ... End Queue:
JOB_STARTER = /shared/lsf/scripts/low-priority-nice-starter.sh "%USRCMD"
badmin reconfig
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- A queue can also be given a nice value in its lsb.queues definition; the starter adds the I/O class.
- The idle I/O class only has an effect with I/O schedulers that support priorities (BFQ, or CFQ on older kernels).

{% endraw %}
