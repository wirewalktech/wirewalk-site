---
layout: script
title: "Require a memory request on every LSF job"
seo_title: "Require a memory request on every LSF job"
description: "LSF esub that rejects jobs with neither a rusage[mem=] reservation nor a -M limit, so hosts are not overcommitted by jobs of unknown size."
summary: "A job that reserves no memory can be dispatched to a host that is already full, and the host then swaps or the OOM killer picks a victim. This esub makes users state how much memory the job needs."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "require-memory-request.sh"
download: /assets/lsf-scripts/require-memory-request.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf require memory reservation", "lsf rusage mem mandatory", "lsf job no memory request", "lsf host overcommit memory"]
related:
  - { slug: default-memory-reservation, title: "Add a default memory reservation to LSF jobs" }
  - { slug: cap-memory-limit, title: "Reject LSF memory limits larger than any host" }
  - { slug: require-run-limit, title: "Require a run limit on every LSF job" }
  - { slug: cap-slots-per-job, title: "Cap the slots a single LSF job can request" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route LSF jobs that request GPUs to the GPU queue" }
---
{% raw %}
## What it does

- Looks for mem= inside a rusage section of the -R string.
- Accepts the job if it is there, or if a -M memory limit was given and ACCEPT_LIMIT_ONLY is 1.
- Rejects everything else with an example, except bmod requests and exempt queues.

## The script

[Download require-memory-request.sh](/assets/lsf-scripts/require-memory-request.sh){: .download-link} 60 lines, Bash.

```bash
#!/bin/bash
# require-memory-request.sh - Require a memory request on every LSF job
#
# A job that reserves no memory can be dispatched to a host that is already
# full, and the host then swaps or the OOM killer picks a victim. This esub
# makes users state how much memory the job needs.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Set to 1 to accept jobs that give only -M without rusage[mem=].
ACCEPT_LIMIT_ONLY=0
# Space-separated queues that do not need a memory request.
EXEMPT_QUEUES=""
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

is_bmod && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
resreq=$(parm LSB_SUB_RES_REQ)
if printf '%s' "$resreq" | grep -Eq 'rusage\[([^]]*[^a-z_])?mem *='; then
    exit 0
fi
if [ "$ACCEPT_LIMIT_ONLY" = 1 ] && [ -n "$(parm LSB_SUB_RLIMIT_RSS)" ]; then
    exit 0
fi
reject "No memory requested. Reserve it, for example:" \
    "bsub -R \"rusage[mem=4GB]\" -M 4GB ..."
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ACCEPT_LIMIT_ONLY` | `0` | Set to 1 to accept jobs that give only -M without rusage[mem=]. |
| `EXEMPT_QUEUES` | `` | Space-separated queues that do not need a memory request. |

## Install

```
cp require-memory-request.sh $LSF_SERVERDIR/esub.needmem
chmod 755 $LSF_SERVERDIR/esub.needmem
# per job:        bsub -a needmem ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="needmem"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- Jobs that get their rusage from an application profile or queue RES_REQ have no mem in the job-level string; exempt those queues or accept the limit only.

{% endraw %}
