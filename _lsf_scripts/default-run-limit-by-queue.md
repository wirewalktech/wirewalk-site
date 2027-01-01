---
layout: script
title: "Set a default LSF run limit per queue"
seo_title: "Set a default LSF run limit per queue"
description: "LSF esub that fills in a per-queue default run limit when bsub was called without -W, giving the scheduler a realistic run time for backfill."
summary: "A job with no run limit is treated as endless, so nothing can be backfilled around it. This esub gives such jobs a modest default per queue and tells the user what it chose."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "LSF esub"
code_language: bash
filename: "default-run-limit-by-queue.sh"
download: /assets/lsf-scripts/default-run-limit-by-queue.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf default run limit", "lsf RUNLIMIT default esub", "lsf backfill no run limit", "lsf set -W automatically"]
related:
  - { slug: require-run-limit, title: "Require a run limit on every LSF job" }
  - { slug: cap-run-limit-by-queue, title: "Cap the LSF run limit per queue with a clear message" }
  - { slug: default-memory-reservation, title: "Add a default memory reservation to LSF jobs" }
  - { slug: default-output-file, title: "Give LSF jobs an output file instead of mailing output" }
  - { slug: require-single-host-span, title: "Keep LSF jobs in the SMP queue on one host" }
---
{% raw %}
## What it does

- Leaves jobs that already carry a run limit untouched, and skips bmod requests.
- Looks up the default for the job's queue.
- Writes LSB_SUB_RLIMIT_RUN in seconds to the modify file and prints a one-line notice.

## The script

[Download default-run-limit-by-queue.sh](/assets/lsf-scripts/default-run-limit-by-queue.sh){: .download-link} 54 lines, Bash.

```bash
#!/bin/bash
# default-run-limit-by-queue.sh - Set a default LSF run limit per queue
#
# A job with no run limit is treated as endless, so nothing can be backfilled
# around it. This esub gives such jobs a modest default per queue and tells
# the user what it chose.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queue:minutes pairs.
DEFAULT_MINUTES="short:30 normal:240 long:1440"
# Default for queues not listed and for jobs without -q.
FALLBACK_MINUTES=60
# Set to 1 to suppress the notice.
QUIET=0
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
# bmod and brestart also run esubs; their parameter file holds only the
# options being changed, so "option is missing" checks must skip them.
is_bmod() {
    [ "$(parm LSB_SUB_MODIFY)" = "Y" ] || [ "$(parm LSB_SUB_RESTART)" = "Y" ]
}
# Look up KEY in a "key:value key:value" table, else print the default.
lookup() {
    for kv in $1; do
        if [ "${kv%%:*}" = "$2" ]; then echo "${kv#*:}"; return; fi
    done
    echo "$3"
}

is_bmod && exit 0
[ -n "$(parm LSB_SUB_RLIMIT_RUN)" ] && exit 0
queue=$(parm LSB_SUB_QUEUE)
minutes=$(lookup "$DEFAULT_MINUTES" "$queue" "$FALLBACK_MINUTES")
modify LSB_SUB_RLIMIT_RUN $((minutes * 60))
[ "$QUIET" = 1 ] || echo "No run limit given: using -W $minutes (minutes)." >&2
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `DEFAULT_MINUTES` | `short:30 normal:240 long:1440` | Space-separated queue:minutes pairs. |
| `FALLBACK_MINUTES` | `60` | Default for queues not listed and for jobs without -q. |
| `QUIET` | `0` | Set to 1 to suppress the notice. |

## Install

```
cp default-run-limit-by-queue.sh $LSF_SERVERDIR/esub.defrun
chmod 755 $LSF_SERVERDIR/esub.defrun
# per job:        bsub -a defrun ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="defrun"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- A default RUNLIMIT in lsb.queues (two values: default and maximum) does this natively; the esub is for defaults that depend on more than the queue, or when you want the notice.

{% endraw %}
