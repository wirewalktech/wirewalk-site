---
layout: script
title: "Require rerunnable jobs in a preemptable LSF queue"
seo_title: "Require rerunnable jobs in a preemptable LSF queue"
description: "LSF esub that marks jobs in preemptable queues as rerunnable, or rejects bsub -rn there, so preempted work is requeued instead of lost."
summary: "A low-priority queue that gives way by requeueing jobs only works if its jobs can restart from the beginning. This esub makes jobs in such queues rerunnable and refuses interactive jobs there."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "require-rerunnable-in-preemptable-queue.sh"
download: /assets/lsf-scripts/require-rerunnable-in-preemptable-queue.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf rerunnable preemption", "bsub -r preemptable queue", "lsf RERUNNABLE esub", "lsf scavenger queue requeue"]
related:
  - { slug: cap-user-priority, title: "Cap the priority users can give their own LSF jobs" }
  - { slug: block-exclusive-jobs, title: "Block bsub -x exclusive jobs outside chosen LSF queues" }
  - { slug: cap-interactive-run-limit, title: "Cap and default the run limit of interactive LSF jobs" }
  - { slug: block-user-pre-exec, title: "Block job-level pre-exec and post-exec commands in LSF" }
  - { slug: default-run-limit-by-queue, title: "Set a default LSF run limit per queue" }
---
{% raw %}
## What it does

- Applies to queues listed in PREEMPTABLE_QUEUES.
- Rejects interactive jobs and jobs submitted with -rn.
- Sets LSB_SUB_RERUNNABLE to Y on jobs that did not ask for it.

## The script

[Download require-rerunnable-in-preemptable-queue.sh](/assets/lsf-scripts/require-rerunnable-in-preemptable-queue.sh){: .download-link} 59 lines, Bash.

```bash
#!/bin/bash
# require-rerunnable-in-preemptable-queue.sh - Require rerunnable jobs in a preemptable LSF queue
#
# A low-priority queue that gives way by requeueing jobs only works if its
# jobs can restart from the beginning. This esub makes jobs in such queues
# rerunnable and refuses interactive jobs there.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues whose jobs may be preempted and requeued.
PREEMPTABLE_QUEUES="scavenger idle"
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

queue=$(parm LSB_SUB_QUEUE)
in_list "$PREEMPTABLE_QUEUES" "$queue" || exit 0
is_bmod && exit 0
if [ "$(parm LSB_SUB_INTERACTIVE)" = "Y" ]; then
    reject "Queue '$queue' is preemptable; interactive jobs cannot be rerun there."
fi
case "$(parm LSB_SUB_RERUNNABLE)" in
    N) reject "Queue '$queue' is preemptable: jobs must be rerunnable (remove -rn)." ;;
    Y) exit 0 ;;
esac
modify LSB_SUB_RERUNNABLE Y
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `PREEMPTABLE_QUEUES` | `scavenger idle` | Space-separated queues whose jobs may be preempted and requeued. |

## Install

```
cp require-rerunnable-in-preemptable-queue.sh $LSF_SERVERDIR/esub.rerun
chmod 755 $LSF_SERVERDIR/esub.rerun
# per job:        bsub -a rerun ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="rerun"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- RERUNNABLE=yes in the queue definition makes every job in the queue rerunnable without an esub; use the esub when you also want the interactive check and the message.

{% endraw %}
