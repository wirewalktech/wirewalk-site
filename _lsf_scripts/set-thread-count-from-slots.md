---
layout: script
title: "Set OMP_NUM_THREADS from the LSF slot count"
seo_title: "Set OMP_NUM_THREADS from the LSF slot count"
description: "LSF esub that exports OMP_NUM_THREADS equal to the -n slot count for single-host jobs through the submission environment file, unless the user set it."
summary: "OpenMP programs start one thread per core of the host unless told otherwise, so a 4-slot job on a 64-core host runs 64 threads. This esub sets the thread count to the slots requested when the job stays on one host."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "LSF esub"
code_language: bash
filename: "set-thread-count-from-slots.sh"
download: /assets/lsf-scripts/set-thread-count-from-slots.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf OMP_NUM_THREADS", "lsf LSB_SUB_MODIFY_ENVFILE example", "lsf openmp too many threads", "lsf esub set environment variable"]
related:
  - { slug: require-single-host-span, title: "Keep LSF jobs in the SMP queue on one host" }
  - { slug: clear-preload-variables, title: "Stop LD_PRELOAD leaking from login sessions into LSF jobs" }
  - { slug: module-environment-starter, title: "LSF job starter that gives jobs a clean module environment" }
  - { slug: default-job-group, title: "Put every LSF job in a per-user job group" }
  - { slug: route-by-slot-count, title: "Route LSF jobs by slot count" }
---
{% raw %}
## What it does

- Does nothing when OMP_NUM_THREADS is already in the submission environment.
- Reads the slot count and checks that the job is single-host (span[hosts=1]) or serial.
- Writes OMP_NUM_THREADS and any extra variables to LSB_SUB_MODIFY_ENVFILE.

## The script

[Download set-thread-count-from-slots.sh](/assets/lsf-scripts/set-thread-count-from-slots.sh){: .download-link} 45 lines, Bash.

```bash
#!/bin/bash
# set-thread-count-from-slots.sh - Set OMP_NUM_THREADS from the LSF slot count
#
# OpenMP programs start one thread per core of the host unless told otherwise,
# so a 4-slot job on a 64-core host runs 64 threads. This esub sets the thread
# count to the slots requested when the job stays on one host.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Other variables to set to the same value.
EXTRA_VARS="MKL_NUM_THREADS OPENBLAS_NUM_THREADS"
# Only set the variables when the job has span[hosts=1] or one slot.
REQUIRE_SINGLE_HOST=1
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}
# bmod and brestart also run esubs; their parameter file holds only the
# options being changed, so "option is missing" checks must skip them.
is_bmod() {
    [ "$(parm LSB_SUB_MODIFY)" = "Y" ] || [ "$(parm LSB_SUB_RESTART)" = "Y" ]
}

is_bmod && exit 0
[ -n "${OMP_NUM_THREADS:-}" ] && exit 0
n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) exit 0 ;; esac
n=${n:-1}
if [ "$REQUIRE_SINGLE_HOST" = 1 ] && [ "$n" -gt 1 ]; then
    case "$(parm LSB_SUB_RES_REQ)" in
        *span\[hosts=1\]*) ;;
        *) exit 0 ;;
    esac
fi
for var in OMP_NUM_THREADS $EXTRA_VARS; do
    echo "$var=$n" >> "$LSB_SUB_MODIFY_ENVFILE"
done
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `EXTRA_VARS` | `MKL_NUM_THREADS OPENBLAS_NUM_THREADS` | Other variables to set to the same value. |
| `REQUIRE_SINGLE_HOST` | `1` | Only set the variables when the job has span[hosts=1] or one slot. |

## Install

```
cp set-thread-count-from-slots.sh $LSF_SERVERDIR/esub.threads
chmod 755 $LSF_SERVERDIR/esub.threads
# per job:        bsub -a threads ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="threads"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- Hybrid MPI and OpenMP jobs need threads per task, not per job; such jobs should set OMP_NUM_THREADS themselves, which this esub respects.

{% endraw %}
