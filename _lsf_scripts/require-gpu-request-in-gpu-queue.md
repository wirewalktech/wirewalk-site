---
layout: script
title: "Keep CPU-only jobs out of the LSF GPU queue"
seo_title: "Keep CPU-only jobs out of the LSF GPU queue"
description: "LSF esub that rejects jobs submitted to GPU queues without a -gpu option or an ngpus rusage, so GPU hosts are not filled with CPU-only work."
summary: "GPU hosts have many cores, so CPU-only jobs in the GPU queue run happily and leave the GPUs idle but unreachable. This esub requires a GPU request in the GPU queues."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "LSF esub"
code_language: bash
filename: "require-gpu-request-in-gpu-queue.sh"
download: /assets/lsf-scripts/require-gpu-request-in-gpu-queue.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf gpu queue cpu only jobs", "lsf require -gpu", "lsf gpu hosts idle gpus", "lsf gpu policy esub"]
related:
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route LSF jobs that request GPUs to the GPU queue" }
  - { slug: cap-gpus-per-job, title: "Cap the GPUs one LSF job can request" }
  - { slug: force-gpu-exclusive-mode, title: "Make LSF GPU jobs exclusive by default" }
  - { slug: require-gpu-option-syntax, title: "Require bsub -gpu instead of raw ngpus rusage strings" }
  - { slug: require-single-host-span, title: "Keep LSF jobs in the SMP queue on one host" }
---
{% raw %}
## What it does

- Applies to queues listed in GPU_QUEUES.
- Looks for a -gpu option in LSB_SUB4_GPU_REQ or ngpus in the -R string.
- Rejects jobs that have neither, unless the queue supplies a default GPU request.

## The script

[Download require-gpu-request-in-gpu-queue.sh](/assets/lsf-scripts/require-gpu-request-in-gpu-queue.sh){: .download-link} 63 lines, Bash.

```bash
#!/bin/bash
# require-gpu-request-in-gpu-queue.sh - Keep CPU-only jobs out of the LSF GPU queue
#
# GPU hosts have many cores, so CPU-only jobs in the GPU queue run happily and
# leave the GPUs idle but unreachable. This esub requires a GPU request in the
# GPU queues.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues that serve GPU hosts.
GPU_QUEUES="gpu gpu_debug"
# Set to 1 if the queues define GPU_REQ, so a job without -gpu still gets a
# GPU.
QUEUE_HAS_DEFAULT_GPU_REQ=0
# Space-separated users allowed to run CPU-only jobs there.
EXEMPT_USERS="lsfadmin"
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

USER_NAME=$(id -un)

is_bmod && exit 0
queue=$(parm LSB_SUB_QUEUE)
in_list "$GPU_QUEUES" "$queue" || exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
[ "$QUEUE_HAS_DEFAULT_GPU_REQ" = 1 ] && exit 0
[ -n "$(parm LSB_SUB4_GPU_REQ)" ] && exit 0
case "$(parm LSB_SUB_RES_REQ)" in *ngpus*) exit 0 ;; esac
reject "Queue '$queue' is for GPU jobs. Request GPUs, for example:" \
    "bsub -q $queue -gpu \"num=1\" ..."
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `GPU_QUEUES` | `gpu gpu_debug` | Space-separated queues that serve GPU hosts. |
| `QUEUE_HAS_DEFAULT_GPU_REQ` | `0` | Set to 1 if the queues define GPU_REQ, so a job without -gpu still gets a GPU. |
| `EXEMPT_USERS` | `lsfadmin` | Space-separated users allowed to run CPU-only jobs there. |

## Install

```
cp require-gpu-request-in-gpu-queue.sh $LSF_SERVERDIR/esub.needgpu
chmod 755 $LSF_SERVERDIR/esub.needgpu
# per job:        bsub -a needgpu ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="needgpu"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
