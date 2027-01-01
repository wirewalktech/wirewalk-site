---
layout: script
title: "Limit how far ahead LSF jobs can be scheduled to start"
seo_title: "Limit how far ahead LSF jobs can be scheduled to start"
description: "LSF esub that rejects bsub -b begin times more than a set number of days in the future, so the queue is not used as a long-term calendar."
summary: "Jobs parked months ahead with -b count against pending limits, outlive the environment they were written for and are usually forgotten. This esub bounds the deferral window."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "cap-deferred-start-time.sh"
download: /assets/lsf-scripts/cap-deferred-start-time.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf bsub -b limit", "lsf begin time far future", "lsf deferred jobs policy", "lsf esub LSB_SUB_BEGIN_TIME"]
related:
  - { slug: cap-run-limit-by-queue, title: "Cap the LSF run limit per queue with a clear message" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large LSF jobs only outside business hours" }
  - { slug: hold-jobs-crossing-maintenance, title: "Keep LSF jobs from running into a maintenance window" }
  - { slug: require-rerunnable-in-preemptable-queue, title: "Require rerunnable jobs in a preemptable LSF queue" }
---
{% raw %}
## What it does

- Reads LSB_SUB_BEGIN_TIME, which holds the begin time in seconds since the epoch.
- Compares it with the current time plus MAX_DEFER_DAYS.
- Rejects later begin times.

## The script

[Download cap-deferred-start-time.sh](/assets/lsf-scripts/cap-deferred-start-time.sh){: .download-link} 44 lines, Bash.

```bash
#!/bin/bash
# cap-deferred-start-time.sh - Limit how far ahead LSF jobs can be scheduled to start
#
# Jobs parked months ahead with -b count against pending limits, outlive the
# environment they were written for and are usually forgotten. This esub
# bounds the deferral window.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Furthest ahead a job may be deferred with bsub -b.
MAX_DEFER_DAYS=14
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

begin=$(parm LSB_SUB_BEGIN_TIME)
[ -z "$begin" ] && exit 0
case "$begin" in *[!0-9]*) exit 0 ;; esac
now=$(date +%s)
if [ "$begin" -gt $((now + MAX_DEFER_DAYS * 86400)) ]; then
    reject "Begin time is more than $MAX_DEFER_DAYS days ahead. Submit closer to the date."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_DEFER_DAYS` | `14` | Furthest ahead a job may be deferred with bsub -b. |

## Install

```
cp cap-deferred-start-time.sh $LSF_SERVERDIR/esub.maxdefer
chmod 755 $LSF_SERVERDIR/esub.maxdefer
# per job:        bsub -a maxdefer ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="maxdefer"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
