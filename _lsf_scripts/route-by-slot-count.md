---
layout: script
title: "Route LSF jobs by slot count"
seo_title: "Route LSF jobs by slot count"
description: "LSF esub that sends serial and small jobs to one queue and large parallel jobs to another, based on bsub -n, when the user did not pick a queue."
summary: "Serial jobs scattered over every host fragment the cluster so that large parallel jobs cannot find whole hosts. Splitting the two into queues bound to different host pools keeps both moving."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "LSF esub"
code_language: bash
filename: "route-by-slot-count.sh"
download: /assets/lsf-scripts/route-by-slot-count.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf route by slots", "lsf serial and parallel queues", "lsf serial jobs fragment hosts", "bsub -n queue selection"]
related:
  - { slug: route-by-run-limit, title: "Route LSF jobs to short, normal or long queues by run limit" }
  - { slug: cap-slots-per-job, title: "Cap the slots a single LSF job can request" }
  - { slug: require-single-host-span, title: "Keep LSF jobs in the SMP queue on one host" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route LSF jobs that request GPUs to the GPU queue" }
  - { slug: set-thread-count-from-slots, title: "Set OMP_NUM_THREADS from the LSF slot count" }
---
{% raw %}
## What it does

- Acts only on new submissions that name no queue.
- Reads the slot count from LSB_SUB_NUM_PROCESSORS, treating a missing value as 1.
- Sets the queue to SMALL_QUEUE up to the threshold and LARGE_QUEUE above it.

## The script

[Download route-by-slot-count.sh](/assets/lsf-scripts/route-by-slot-count.sh){: .download-link} 51 lines, Bash.

```bash
#!/bin/bash
# route-by-slot-count.sh - Route LSF jobs by slot count
#
# Serial jobs scattered over every host fragment the cluster so that large
# parallel jobs cannot find whole hosts. Splitting the two into queues bound
# to different host pools keeps both moving.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Jobs with at most this many slots go to SMALL_QUEUE.
SMALL_MAX_SLOTS=16
# Queue for serial and small jobs.
SMALL_QUEUE="small"
# Queue for larger jobs.
LARGE_QUEUE="parallel"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}
# Change one bsub option for this job.
modify() {
    if printf '%s' "$2" | grep -Eq '^(Y|N|SUB_RESET|[0-9]+)$'; then
        echo "$1=$2" >> "$LSB_SUB_MODIFY_FILE"
    else
        echo "$1=\"$2\"" >> "$LSB_SUB_MODIFY_FILE"
    fi
}
# bmod and brestart also run esubs; their parameter file holds only the
# options being changed, so "option is missing" checks must skip them.
is_bmod() {
    [ "$(parm LSB_SUB_MODIFY)" = "Y" ] || [ "$(parm LSB_SUB_RESTART)" = "Y" ]
}

is_bmod && exit 0
[ -n "$(parm LSB_SUB_QUEUE)" ] && exit 0
n=$(parm LSB_SUB_MAX_NUM_PROCESSORS)
[ -z "$n" ] && n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) n=1 ;; esac
if [ "${n:-1}" -le "$SMALL_MAX_SLOTS" ]; then
    modify LSB_SUB_QUEUE "$SMALL_QUEUE"
else
    modify LSB_SUB_QUEUE "$LARGE_QUEUE"
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SMALL_MAX_SLOTS` | `16` | Jobs with at most this many slots go to SMALL_QUEUE. |
| `SMALL_QUEUE` | `small` | Queue for serial and small jobs. |
| `LARGE_QUEUE` | `parallel` | Queue for larger jobs. |

## Install

```
cp route-by-slot-count.sh $LSF_SERVERDIR/esub.sizeq
chmod 755 $LSF_SERVERDIR/esub.sizeq
# per job:        bsub -a sizeq ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="sizeq"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
