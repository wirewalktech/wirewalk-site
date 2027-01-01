---
layout: script
title: "Route LSF jobs that request GPUs to the GPU queue"
seo_title: "Route LSF jobs that request GPUs to the GPU queue"
description: "LSF esub that moves jobs with a -gpu option or an ngpus rusage into the GPU queue when no queue was named, and rejects GPU requests in CPU queues."
summary: "Users forget -q gpu, and a GPU request in a CPU queue pends forever on hosts that have no GPUs. This esub puts GPU work in the right queue at submission."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "LSF esub"
code_language: bash
filename: "route-gpu-jobs-to-gpu-queue.sh"
download: /assets/lsf-scripts/route-gpu-jobs-to-gpu-queue.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf gpu queue routing", "bsub -gpu wrong queue", "lsf esub change queue", "lsf route gpu jobs"]
related:
  - { slug: require-gpu-request-in-gpu-queue, title: "Keep CPU-only jobs out of the LSF GPU queue" }
  - { slug: cap-gpus-per-job, title: "Cap the GPUs one LSF job can request" }
  - { slug: route-by-run-limit, title: "Route LSF jobs to short, normal or long queues by run limit" }
  - { slug: route-large-memory-jobs, title: "Route high-memory LSF jobs to the himem queue" }
  - { slug: cap-run-limit-by-queue, title: "Cap the LSF run limit per queue with a clear message" }
---
{% raw %}
## What it does

- Detects a GPU request from LSB_SUB4_GPU_REQ or from ngpus in the -R string.
- If no queue was named, sets LSB_SUB_QUEUE to GPU_QUEUE.
- If a queue outside GPU_QUEUES was named, rejects the job with the queue to use.

## The script

[Download route-gpu-jobs-to-gpu-queue.sh](/assets/lsf-scripts/route-gpu-jobs-to-gpu-queue.sh){: .download-link} 60 lines, Bash.

```bash
#!/bin/bash
# route-gpu-jobs-to-gpu-queue.sh - Route LSF jobs that request GPUs to the GPU queue
#
# Users forget -q gpu, and a GPU request in a CPU queue pends forever on hosts
# that have no GPUs. This esub puts GPU work in the right queue at submission.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Queue that GPU jobs are routed to.
GPU_QUEUE="gpu"
# Space-separated queues where GPU requests are valid.
GPU_QUEUES="gpu gpu_debug gpu_interactive"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}
# Reject the job. An esub that aborts must not write to the modify files.
reject() {
    echo "$*" >&2
    exit "${LSB_SUB_ABORT_VALUE:-97}"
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
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

gpu=$(parm LSB_SUB4_GPU_REQ)
resreq=$(parm LSB_SUB_RES_REQ)
case "$resreq" in *ngpus*) gpu=${gpu:-rusage} ;; esac
[ -z "$gpu" ] && exit 0
queue=$(parm LSB_SUB_QUEUE)
if [ -z "$queue" ]; then
    is_bmod && exit 0
    modify LSB_SUB_QUEUE "$GPU_QUEUE"
    exit 0
fi
in_list "$GPU_QUEUES" "$queue" && exit 0
reject "This job requests GPUs but queue '$queue' has none. Use -q $GPU_QUEUE."
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `GPU_QUEUE` | `gpu` | Queue that GPU jobs are routed to. |
| `GPU_QUEUES` | `gpu gpu_debug gpu_interactive` | Space-separated queues where GPU requests are valid. |

## Install

```
cp route-gpu-jobs-to-gpu-queue.sh $LSF_SERVERDIR/esub.gpuq
chmod 755 $LSF_SERVERDIR/esub.gpuq
# per job:        bsub -a gpuq ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="gpuq"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- A job whose GPU request comes from the queue or application profile (GPU_REQ) has nothing in the job-level options and is not detected.

{% endraw %}
