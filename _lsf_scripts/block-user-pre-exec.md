---
layout: script
title: "Block job-level pre-exec and post-exec commands in LSF"
seo_title: "Block job-level pre-exec and post-exec commands in LSF"
description: "LSF esub that rejects bsub -E and -Ep commands outside listed queues, since a failing user pre-exec makes a job bounce between hosts indefinitely."
summary: "A user pre-exec command that exits non-zero sends the job back to the queue to be tried on the next host, and the next, so one bad script churns through the cluster. Most sites have no need for job-level pre-exec."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "block-user-pre-exec.sh"
download: /assets/lsf-scripts/block-user-pre-exec.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf bsub -E disable", "lsf user pre-exec policy", "lsf job bounces between hosts pre-exec", "lsf LOCAL_MAX_PREEXEC_RETRY"]
related:
  - { slug: restrict-host-selection, title: "Stop LSF users pinning jobs to specific hosts" }
  - { slug: check-filesystems-pre-exec, title: "Check required filesystems in an LSF pre-exec" }
  - { slug: block-exclusive-jobs, title: "Block bsub -x exclusive jobs outside chosen LSF queues" }
  - { slug: block-reserved-resources-in-resreq, title: "Stop LSF users requesting admin-only resources" }
  - { slug: remove-job-scratch-dir, title: "Remove the per-job scratch directory in an LSF post-exec" }
---
{% raw %}
## What it does

- Checks the parameter file for LSB_SUB_PRE_EXEC and LSB_SUB3_POST_EXEC.
- Accepts the job when neither is set or the queue is in ALLOWED_QUEUES.
- Rejects otherwise and points to the job script as the place for setup steps.

## The script

[Download block-user-pre-exec.sh](/assets/lsf-scripts/block-user-pre-exec.sh){: .download-link} 54 lines, Bash.

```bash
#!/bin/bash
# block-user-pre-exec.sh - Block job-level pre-exec and post-exec commands in LSF
#
# A user pre-exec command that exits non-zero sends the job back to the queue
# to be tried on the next host, and the next, so one bad script churns through
# the cluster. Most sites have no need for job-level pre-exec.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues where bsub -E and -Ep are allowed.
ALLOWED_QUEUES=""
# Set to 0 to allow job-level post-exec (-Ep) everywhere.
BLOCK_POST_EXEC=1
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
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

queue=$(parm LSB_SUB_QUEUE)
in_list "$ALLOWED_QUEUES" "$queue" && exit 0
if [ -n "$(parm LSB_SUB_PRE_EXEC)" ]; then
    reject "Job-level pre-exec commands (bsub -E) are not allowed. Put setup" \
        "steps at the top of the job script."
fi
if [ "$BLOCK_POST_EXEC" = 1 ] && [ -n "$(parm LSB_SUB3_POST_EXEC)" ]; then
    reject "Job-level post-exec commands (bsub -Ep) are not allowed."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ALLOWED_QUEUES` | `` | Space-separated queues where bsub -E and -Ep are allowed. |
| `BLOCK_POST_EXEC` | `1` | Set to 0 to allow job-level post-exec (-Ep) everywhere. |

## Install

```
cp block-user-pre-exec.sh $LSF_SERVERDIR/esub.nopreexec
chmod 755 $LSF_SERVERDIR/esub.nopreexec
# per job:        bsub -a nopreexec ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="nopreexec"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- LOCAL_MAX_PREEXEC_RETRY in lsb.queues caps how often a failing pre-exec is retried; set it even if you allow -E.

{% endraw %}
