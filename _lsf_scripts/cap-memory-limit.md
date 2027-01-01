---
layout: script
title: "Reject LSF memory limits larger than any host"
seo_title: "Reject LSF memory limits larger than any host"
description: "LSF esub that rejects -M memory limits above the size of the largest host, or above a per-queue cap, before the job pends forever."
summary: "A job that asks for more memory than any host has never starts, and its pending reason is easy to miss. This esub compares the -M value with what the cluster can offer."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "cap-memory-limit.sh"
download: /assets/lsf-scripts/cap-memory-limit.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf memory limit too large", "bsub -M max", "lsf job pending never runs memory", "lsf esub memory check"]
related:
  - { slug: require-memory-request, title: "Require a memory request on every LSF job" }
  - { slug: route-large-memory-jobs, title: "Route high-memory LSF jobs to the himem queue" }
  - { slug: cap-slots-per-job, title: "Cap the slots a single LSF job can request" }
  - { slug: require-single-host-span, title: "Keep LSF jobs in the SMP queue on one host" }
  - { slug: default-memory-reservation, title: "Add a default memory reservation to LSF jobs" }
---
{% raw %}
## What it does

- Reads LSB_SUB_RLIMIT_RSS from the parameter file.
- Converts it to megabytes using the configured unit.
- Rejects values above the per-queue or default maximum.

## The script

[Download cap-memory-limit.sh](/assets/lsf-scripts/cap-memory-limit.sh){: .download-link} 59 lines, Bash.

```bash
#!/bin/bash
# cap-memory-limit.sh - Reject LSF memory limits larger than any host
#
# A job that asks for more memory than any host has never starts, and its
# pending reason is easy to miss. This esub compares the -M value with what
# the cluster can offer.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Size in KB of one unit of the -M value as it appears in the parameter file.
# 1 if LSF_UNIT_FOR_LIMITS is unset (KB), 1024 for MB, 1048576 for GB.
LIMIT_UNIT_KB=1
# Space-separated queue:megabytes pairs.
MAX_MB="normal:256000 himem:2000000"
# Limit for queues not listed.
DEFAULT_MAX_MB=256000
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

raw=$(parm LSB_SUB_RLIMIT_RSS)
[ -z "$raw" ] && exit 0
case "$raw" in *[!0-9]*) exit 0 ;; esac
queue=$(parm LSB_SUB_QUEUE)
mb=$((raw * LIMIT_UNIT_KB / 1024))
max=$(lookup "$MAX_MB" "$queue" "$DEFAULT_MAX_MB")
if [ "$mb" -gt "$max" ]; then
    reject "Memory limit of ${mb} MB is more than queue '${queue:-default}' can" \
        "provide (${max} MB). The job could never run."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LIMIT_UNIT_KB` | `1` | Size in KB of one unit of the -M value as it appears in the parameter file. 1 if LSF_UNIT_FOR_LIMITS is unset (KB), 1024 for MB, 1048576 for GB. |
| `MAX_MB` | `normal:256000 himem:2000000` | Space-separated queue:megabytes pairs. |
| `DEFAULT_MAX_MB` | `256000` | Limit for queues not listed. |

## Install

```
cp cap-memory-limit.sh $LSF_SERVERDIR/esub.maxmem
chmod 755 $LSF_SERVERDIR/esub.maxmem
# per job:        bsub -a maxmem ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="maxmem"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The IBM documentation does not state the unit of LSB_SUB_RLIMIT_RSS in the parameter file. Print the file from a test esub on your cluster and set LIMIT_UNIT_KB to match before enabling.

{% endraw %}
