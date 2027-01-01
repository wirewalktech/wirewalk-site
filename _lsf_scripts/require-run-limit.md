---
layout: script
title: "Require a run limit on every LSF job"
seo_title: "Require a run limit on every LSF job"
description: "LSF esub that rejects bsub submissions without a -W run limit, so the scheduler can backfill and plan around reservations and maintenance."
summary: "Jobs without a run limit are assumed to run forever, so LSF cannot backfill around them or tell users when work will start. This esub makes -W mandatory outside the queues you exempt."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "require-run-limit.sh"
download: /assets/lsf-scripts/require-run-limit.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf require run limit", "lsf esub reject job without -W", "bsub -W mandatory", "lsf esub example"]
related:
  - { slug: cap-run-limit-by-queue, title: "Cap the LSF run limit per queue with a clear message" }
  - { slug: default-run-limit-by-queue, title: "Set a default LSF run limit per queue" }
  - { slug: require-memory-request, title: "Require a memory request on every LSF job" }
  - { slug: cap-memory-limit, title: "Reject LSF memory limits larger than any host" }
---
{% raw %}
## What it does

- Reads LSB_SUB_RLIMIT_RUN and LSB_SUB_QUEUE from the bsub parameter file.
- Skips bmod and brestart requests, exempt queues and exempt users.
- Rejects the submission with an example when no run limit was given.

## The script

[Download require-run-limit.sh](/assets/lsf-scripts/require-run-limit.sh){: .download-link} 59 lines, Bash.

```bash
#!/bin/bash
# require-run-limit.sh - Require a run limit on every LSF job
#
# Jobs without a run limit are assumed to run forever, so LSF cannot backfill
# around them or tell users when work will start. This esub makes -W mandatory
# outside the queues you exempt.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues where a missing run limit is allowed (give them a
# RUNLIMIT default in lsb.queues).
EXEMPT_QUEUES="interactive"
# Space-separated users that are never rejected.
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
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
if [ -z "$(parm LSB_SUB_RLIMIT_RUN)" ]; then
    reject "No run limit given. Add one, for example: bsub -W 2:00 ..."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `EXEMPT_QUEUES` | `interactive` | Space-separated queues where a missing run limit is allowed (give them a RUNLIMIT default in lsb.queues). |
| `EXEMPT_USERS` | `lsfadmin` | Space-separated users that are never rejected. |

## Install

```
cp require-run-limit.sh $LSF_SERVERDIR/esub.runlimit
chmod 755 $LSF_SERVERDIR/esub.runlimit
# per job:        bsub -a runlimit ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="runlimit"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- An esub runs on the submission host as the submitting user. Treat it as a guard against mistakes and back it with queue-level RUNLIMIT for enforcement.

{% endraw %}
