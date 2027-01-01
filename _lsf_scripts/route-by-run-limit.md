---
layout: script
title: "Route LSF jobs to short, normal or long queues by run limit"
seo_title: "Route LSF jobs to short, normal or long queues by run limit"
description: "LSF esub that picks the queue from the -W run limit when the user named no queue, so short jobs reach the fast queue without any extra option."
summary: "Most users submit everything to the default queue, so five-minute jobs wait behind two-day ones even where a short queue exists. This esub sorts jobs by run limit at submission."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: queue-routing
category_title: "Queue routing"
kind_label: "LSF esub"
code_language: bash
filename: "route-by-run-limit.sh"
download: /assets/lsf-scripts/route-by-run-limit.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf route queue by run limit", "lsf short queue automatic", "lsf default queue by run limit", "lsf esub queue selection"]
related:
  - { slug: cap-run-limit-by-queue, title: "Cap the LSF run limit per queue with a clear message" }
  - { slug: route-by-slot-count, title: "Route LSF jobs by slot count" }
  - { slug: route-large-memory-jobs, title: "Route high-memory LSF jobs to the himem queue" }
  - { slug: route-interactive-jobs, title: "Route interactive LSF jobs to the interactive queue" }
  - { slug: block-exclusive-jobs, title: "Block bsub -x exclusive jobs outside chosen LSF queues" }
---
{% raw %}
## What it does

- Acts only on new submissions with no -q, or with -q set to the routing queue name.
- Walks the minutes:queue tiers in order and picks the first tier that covers the run limit.
- Rejects run limits longer than the last tier; jobs without a run limit go to NO_LIMIT_QUEUE.

## The script

[Download route-by-run-limit.sh](/assets/lsf-scripts/route-by-run-limit.sh){: .download-link} 65 lines, Bash.

```bash
#!/bin/bash
# route-by-run-limit.sh - Route LSF jobs to short, normal or long queues by run limit
#
# Most users submit everything to the default queue, so five-minute jobs wait
# behind two-day ones even where a short queue exists. This esub sorts jobs by
# run limit at submission.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated maxminutes:queue pairs, shortest first.
TIERS="120:short 2880:normal 10080:long"
# Queue name that means 'choose for me'.
ROUTING_QUEUE="auto"
# Queue for jobs submitted without -W.
NO_LIMIT_QUEUE="short"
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

is_bmod && exit 0
queue=$(parm LSB_SUB_QUEUE)
if [ -n "$queue" ] && [ "$queue" != "$ROUTING_QUEUE" ]; then
    exit 0
fi
limit_s=$(parm LSB_SUB_RLIMIT_RUN)
case "$limit_s" in *[!0-9]*) limit_s="" ;; esac
if [ -z "$limit_s" ]; then
    modify LSB_SUB_QUEUE "$NO_LIMIT_QUEUE"
    exit 0
fi
last=0
for tier in $TIERS; do
    last=${tier%%:*}
    if [ "$limit_s" -le $((last * 60)) ]; then
        modify LSB_SUB_QUEUE "${tier#*:}"
        exit 0
    fi
done
reject "Run limit of $((limit_s / 60)) minutes is longer than any queue allows ($last)."
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `TIERS` | `120:short 2880:normal 10080:long` | Space-separated maxminutes:queue pairs, shortest first. |
| `ROUTING_QUEUE` | `auto` | Queue name that means 'choose for me'. |
| `NO_LIMIT_QUEUE` | `short` | Queue for jobs submitted without -W. |

## Install

```
cp route-by-run-limit.sh $LSF_SERVERDIR/esub.timeq
chmod 755 $LSF_SERVERDIR/esub.timeq
# per job:        bsub -a timeq ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="timeq"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- A list of default queues in lsb.params lets LSF pick the first one that accepts the job, which covers simple cases without an esub.

{% endraw %}
