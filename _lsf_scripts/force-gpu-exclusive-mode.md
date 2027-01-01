---
layout: script
title: "Make LSF GPU jobs exclusive by default"
seo_title: "Make LSF GPU jobs exclusive by default"
description: "LSF esub that adds j_exclusive=yes to bsub -gpu requests which do not set it, so two jobs are not placed on the same GPU unless the user asks."
summary: "In shared mode LSF may place several jobs on one GPU, and the second job then fails with out-of-memory or halves the first one's speed. This esub makes exclusive use the default while still honoring an explicit choice."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "LSF esub"
code_language: bash
filename: "force-gpu-exclusive-mode.sh"
download: /assets/lsf-scripts/force-gpu-exclusive-mode.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf gpu j_exclusive", "lsf two jobs same gpu", "bsub -gpu exclusive default", "lsf gpu sharing policy"]
related:
  - { slug: cap-gpus-per-job, title: "Cap the GPUs one LSF job can request" }
  - { slug: require-gpu-request-in-gpu-queue, title: "Keep CPU-only jobs out of the LSF GPU queue" }
  - { slug: check-gpus-pre-exec, title: "Check GPU health in an LSF pre-exec" }
  - { slug: require-gpu-option-syntax, title: "Require bsub -gpu instead of raw ngpus rusage strings" }
  - { slug: block-exclusive-jobs, title: "Block bsub -x exclusive jobs outside chosen LSF queues" }
---
{% raw %}
## What it does

- Reads the -gpu string from LSB_SUB4_GPU_REQ.
- Leaves it alone if it already sets j_exclusive, or uses mode=exclusive_process, or the queue is in SHARED_QUEUES.
- Otherwise appends j_exclusive=yes and writes the new string to the modify file.

## The script

[Download force-gpu-exclusive-mode.sh](/assets/lsf-scripts/force-gpu-exclusive-mode.sh){: .download-link} 46 lines, Bash.

```bash
#!/bin/bash
# force-gpu-exclusive-mode.sh - Make LSF GPU jobs exclusive by default
#
# In shared mode LSF may place several jobs on one GPU, and the second job
# then fails with out-of-memory or halves the first one's speed. This esub
# makes exclusive use the default while still honoring an explicit choice.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues where GPU sharing stays the default.
SHARED_QUEUES="gpu_shared"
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
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

req=$(parm LSB_SUB4_GPU_REQ)
[ -z "$req" ] && exit 0
in_list "$SHARED_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
case "$req" in
    *j_exclusive=*|*mode=exclusive_process*) exit 0 ;;
    -) modify LSB_SUB4_GPU_REQ "num=1:j_exclusive=yes" ;;
    *) modify LSB_SUB4_GPU_REQ "$req:j_exclusive=yes" ;;
esac
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SHARED_QUEUES` | `gpu_shared` | Space-separated queues where GPU sharing stays the default. |

## Install

```
cp force-gpu-exclusive-mode.sh $LSF_SERVERDIR/esub.gpuexcl
chmod 755 $LSF_SERVERDIR/esub.gpuexcl
# per job:        bsub -a gpuexcl ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="gpuexcl"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- Setting j_exclusive=yes in LSB_GPU_REQ in lsf.conf or GPU_REQ in the queue gives a cluster or queue default without an esub, subject to how your version merges GPU requirements from different levels.

{% endraw %}
