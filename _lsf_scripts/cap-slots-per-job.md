---
layout: script
title: "Cap the slots a single LSF job can request"
seo_title: "Cap the slots a single LSF job can request"
description: "LSF esub that rejects bsub -n requests above a per-queue slot limit and catches a minimum larger than the maximum, with a message naming the limit."
summary: "A very large parallel request sits at the head of the queue while LSF reserves slots for it, delaying everything behind. This esub sets a per-queue ceiling on job size at submission."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "cap-slots-per-job.sh"
download: /assets/lsf-scripts/cap-slots-per-job.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf max slots per job", "bsub -n limit", "lsf limit job size esub", "lsf large parallel job blocks queue"]
related:
  - { slug: cap-run-limit-by-queue, title: "Cap the LSF run limit per queue with a clear message" }
  - { slug: route-by-slot-count, title: "Route LSF jobs by slot count" }
  - { slug: require-single-host-span, title: "Keep LSF jobs in the SMP queue on one host" }
  - { slug: restrict-submit-hosts, title: "Allow LSF job submission only from login hosts" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route LSF jobs that request GPUs to the GPU queue" }
---
{% raw %}
## What it does

- Reads the minimum and maximum slot counts from LSB_SUB_NUM_PROCESSORS and LSB_SUB_MAX_NUM_PROCESSORS.
- Uses the larger of the two as the job's size.
- Rejects the job when that size is above the limit for its queue.

## The script

[Download cap-slots-per-job.sh](/assets/lsf-scripts/cap-slots-per-job.sh){: .download-link} 67 lines, Bash.

```bash
#!/bin/bash
# cap-slots-per-job.sh - Cap the slots a single LSF job can request
#
# A very large parallel request sits at the head of the queue while LSF
# reserves slots for it, delaying everything behind. This esub sets a per-
# queue ceiling on job size at submission.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queue:slots pairs.
MAX_SLOTS="short:64 normal:1024"
# Limit for queues not listed.
DEFAULT_MAX_SLOTS=1024
# Space-separated users not subject to the limit.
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
# Look up KEY in a "key:value key:value" table, else print the default.
lookup() {
    for kv in $1; do
        if [ "${kv%%:*}" = "$2" ]; then echo "${kv#*:}"; return; fi
    done
    echo "$3"
}
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

USER_NAME=$(id -un)

in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
min=$(parm LSB_SUB_NUM_PROCESSORS)
max=$(parm LSB_SUB_MAX_NUM_PROCESSORS)
case "${min:-0}${max:-0}" in *[!0-9]*) exit 0 ;; esac
size=${min:-1}
[ -n "$max" ] && [ "$max" -gt "$size" ] && size=$max
queue=$(parm LSB_SUB_QUEUE)
limit=$(lookup "$MAX_SLOTS" "$queue" "$DEFAULT_MAX_SLOTS")
if [ "$size" -gt "$limit" ]; then
    reject "Job asks for $size slots; queue '${queue:-default}' allows $limit per job."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_SLOTS` | `short:64 normal:1024` | Space-separated queue:slots pairs. |
| `DEFAULT_MAX_SLOTS` | `1024` | Limit for queues not listed. |
| `EXEMPT_USERS` | `lsfadmin` | Space-separated users not subject to the limit. |

## Install

```
cp cap-slots-per-job.sh $LSF_SERVERDIR/esub.maxslots
chmod 755 $LSF_SERVERDIR/esub.maxslots
# per job:        bsub -a maxslots ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="maxslots"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
