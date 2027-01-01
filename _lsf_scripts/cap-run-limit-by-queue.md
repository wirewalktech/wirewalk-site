---
layout: script
title: "Cap the LSF run limit per queue with a clear message"
seo_title: "Cap the LSF run limit per queue with a clear message"
description: "LSF esub that rejects -W run limits above a per-queue maximum and tells the user which queue accepts longer jobs, instead of a terse bsub error."
summary: "When a run limit exceeds the queue's RUNLIMIT, bsub answers with a one-line error that does not say what the limit is. This esub applies the same limits from one table and names the queue to use instead."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "cap-run-limit-by-queue.sh"
download: /assets/lsf-scripts/cap-run-limit-by-queue.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf max run limit per queue", "lsf RUNLIMIT error message", "lsf esub run limit check", "bsub -W too long"]
related:
  - { slug: require-run-limit, title: "Require a run limit on every LSF job" }
  - { slug: route-by-run-limit, title: "Route LSF jobs to short, normal or long queues by run limit" }
  - { slug: block-bmod-run-limit-increase, title: "Stop LSF users changing run limits with bmod" }
  - { slug: require-memory-request, title: "Require a memory request on every LSF job" }
  - { slug: default-run-limit-by-queue, title: "Set a default LSF run limit per queue" }
---
{% raw %}
## What it does

- Reads the run limit in seconds and the queue from the parameter file.
- Looks up the queue's maximum in MAX_MINUTES, falling back to the default.
- Rejects longer requests, including bmod requests that raise the limit.

## The script

[Download cap-run-limit-by-queue.sh](/assets/lsf-scripts/cap-run-limit-by-queue.sh){: .download-link} 57 lines, Bash.

```bash
#!/bin/bash
# cap-run-limit-by-queue.sh - Cap the LSF run limit per queue with a clear message
#
# When a run limit exceeds the queue's RUNLIMIT, bsub answers with a one-line
# error that does not say what the limit is. This esub applies the same limits
# from one table and names the queue to use instead.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queue:minutes pairs.
MAX_MINUTES="short:120 normal:2880 long:10080"
# Limit for queues not listed and for jobs submitted without -q.
DEFAULT_MAX_MINUTES=2880
# Queue named in the message as the place for long jobs.
LONGEST_QUEUE="long"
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

limit_s=$(parm LSB_SUB_RLIMIT_RUN)
[ -z "$limit_s" ] && exit 0
case "$limit_s" in *[!0-9]*) exit 0 ;; esac   # SUB_RESET or unexpected value
queue=$(parm LSB_SUB_QUEUE)
max_min=$(lookup "$MAX_MINUTES" "$queue" "$DEFAULT_MAX_MINUTES")
if [ "$limit_s" -gt $((max_min * 60)) ]; then
    reject "Run limit of $((limit_s / 60)) minutes exceeds the ${max_min}-minute" \
        "limit of queue '${queue:-default}'. Longer jobs go to queue '$LONGEST_QUEUE'."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_MINUTES` | `short:120 normal:2880 long:10080` | Space-separated queue:minutes pairs. |
| `DEFAULT_MAX_MINUTES` | `2880` | Limit for queues not listed and for jobs submitted without -q. |
| `LONGEST_QUEUE` | `long` | Queue named in the message as the place for long jobs. |

## Install

```
cp cap-run-limit-by-queue.sh $LSF_SERVERDIR/esub.maxrun
chmod 755 $LSF_SERVERDIR/esub.maxrun
# per job:        bsub -a maxrun ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="maxrun"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The parameter file gives the run limit in seconds even though bsub -W takes minutes.
- If ABS_RUNLIMIT is not set, LSF normalizes run limits by host CPU factor; the esub compares the raw value.

{% endraw %}
