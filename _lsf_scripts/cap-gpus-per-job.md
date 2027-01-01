---
layout: script
title: "Cap the GPUs one LSF job can request"
seo_title: "Cap the GPUs one LSF job can request"
description: "LSF esub that reads num= from the bsub -gpu string and rejects jobs asking for more GPUs than a per-queue limit allows, naming both numbers."
summary: "GPUs are the scarcest resource on most clusters, and one job holding all of them blocks every other user for its whole run limit. This esub sets a per-job ceiling by queue."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "LSF esub"
code_language: bash
filename: "cap-gpus-per-job.sh"
download: /assets/lsf-scripts/cap-gpus-per-job.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf max gpus per job", "bsub -gpu num limit", "lsf gpu hogging", "lsf esub LSB_SUB4_GPU_REQ"]
related:
  - { slug: require-gpu-request-in-gpu-queue, title: "Keep CPU-only jobs out of the LSF GPU queue" }
  - { slug: force-gpu-exclusive-mode, title: "Make LSF GPU jobs exclusive by default" }
  - { slug: require-gpu-option-syntax, title: "Require bsub -gpu instead of raw ngpus rusage strings" }
  - { slug: kill-leftover-gpu-processes, title: "Kill an LSF job's leftover GPU processes" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route LSF jobs that request GPUs to the GPU queue" }
---
{% raw %}
## What it does

- Extracts the GPU count from the num= keyword of LSB_SUB4_GPU_REQ.
- Looks up the limit for the job's queue.
- Rejects the job when the count is above the limit.

## The script

[Download cap-gpus-per-job.sh](/assets/lsf-scripts/cap-gpus-per-job.sh){: .download-link} 64 lines, Bash.

```bash
#!/bin/bash
# cap-gpus-per-job.sh - Cap the GPUs one LSF job can request
#
# GPUs are the scarcest resource on most clusters, and one job holding all of
# them blocks every other user for its whole run limit. This esub sets a per-
# job ceiling by queue.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queue:count pairs.
MAX_GPUS="gpu_debug:1 gpu_interactive:1 gpu:8"
# Limit for queues not listed.
DEFAULT_MAX_GPUS=4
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
# Look up KEY in a "key:value key:value" table, else print the default.
lookup() {
    for kv in $1; do
        if [ "${kv%%:*}" = "$2" ]; then echo "${kv#*:}"; return; fi
    done
    echo "$3"
}

# Number of GPUs asked for with -gpu "num=N[...]"; "-" or an empty string
# means the site default of one.
gpu_num() {
    case "$1" in
        ""|-) echo 1 ;;
        *num=*) printf '%s' "$1" | sed -n 's/.*num=\([0-9][0-9]*\).*/\1/p' ;;
        *) echo 1 ;;
    esac
}

req=$(parm LSB_SUB4_GPU_REQ)
[ -z "$req" ] && exit 0
num=$(gpu_num "$req")
queue=$(parm LSB_SUB_QUEUE)
limit=$(lookup "$MAX_GPUS" "$queue" "$DEFAULT_MAX_GPUS")
if [ "${num:-1}" -gt "$limit" ]; then
    reject "Job requests $num GPUs; queue '${queue:-default}' allows $limit per job."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_GPUS` | `gpu_debug:1 gpu_interactive:1 gpu:8` | Space-separated queue:count pairs. |
| `DEFAULT_MAX_GPUS` | `4` | Limit for queues not listed. |

## Install

```
cp cap-gpus-per-job.sh $LSF_SERVERDIR/esub.maxgpu
chmod 755 $LSF_SERVERDIR/esub.maxgpu
# per job:        bsub -a maxgpu ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="maxgpu"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- num= counts GPUs per host unless the request says per task. A multi-host job can therefore hold more GPUs than the number checked here.
- GPU requests written as rusage[ngpus_physical=N] in -R are not parsed by this esub.

{% endraw %}
