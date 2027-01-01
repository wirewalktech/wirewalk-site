---
layout: script
title: "Cap the size of LSF job arrays per queue"
seo_title: "Cap the size of LSF job arrays per queue"
description: "LSF esub that parses the index range in bsub -J and rejects job arrays with more elements than a per-queue limit, reporting the count it found."
summary: "The array size limit in lsb.params is one number for the whole cluster. This esub applies per-queue limits, so a debug queue can refuse a thousand-element array that the batch queue accepts."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: arrays-interactive
category_title: "Job arrays and interactive jobs"
kind_label: "LSF esub"
code_language: bash
filename: "cap-array-size.sh"
download: /assets/lsf-scripts/cap-array-size.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf max job array size per queue", "lsf job array size limit", "bsub -J array too large", "lsf array limit esub"]
related:
  - { slug: default-array-slot-limit, title: "Give LSF job arrays a default concurrency limit" }
  - { slug: block-arrays-in-queues, title: "Block job arrays in selected LSF queues" }
  - { slug: throttle-submission-rate, title: "Throttle LSF job submissions per user per minute" }
  - { slug: cap-interactive-run-limit, title: "Cap and default the run limit of interactive LSF jobs" }
  - { slug: cap-run-limit-by-queue, title: "Cap the LSF run limit per queue with a clear message" }
---
{% raw %}
## What it does

- Parses start, end and step from the index list in LSB_SUB_JOB_NAME.
- Computes the number of elements.
- Rejects arrays above the limit for the job's queue.

## The script

[Download cap-array-size.sh](/assets/lsf-scripts/cap-array-size.sh){: .download-link} 66 lines, Bash.

```bash
#!/bin/bash
# cap-array-size.sh - Cap the size of LSF job arrays per queue
#
# The array size limit in lsb.params is one number for the whole cluster. This
# esub applies per-queue limits, so a debug queue can refuse a thousand-
# element array that the batch queue accepts.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queue:count pairs.
MAX_ELEMENTS="debug:10 gpu:500"
# Limit for queues not listed.
DEFAULT_MAX_ELEMENTS=5000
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

# Print "start end sSTEP" for a job name such as name[1-100:2]%10 (the step
# keeps an "s" prefix so an absent step is still a word). Prints nothing
# when the name has no array index list.
array_spec() {
    printf '%s' "$1" | sed -n 's/^[^[]*\[\([0-9][0-9]*\)-\([0-9][0-9]*\)\(:\([0-9][0-9]*\)\)\{0,1\}[^]]*\]\(%[0-9][0-9]*\)\{0,1\}$/\1 \2 s\4/p'
}

spec=$(array_spec "$(parm LSB_SUB_JOB_NAME)")
[ -z "$spec" ] && exit 0
# shellcheck disable=SC2086
set -- $spec
start=$1; end=$2; step=${3#s}
[ "${step:-0}" -lt 1 ] && step=1
count=$(( (end - start) / step + 1 ))
queue=$(parm LSB_SUB_QUEUE)
limit=$(lookup "$MAX_ELEMENTS" "$queue" "$DEFAULT_MAX_ELEMENTS")
if [ "$count" -gt "$limit" ]; then
    reject "Array has $count elements; queue '${queue:-default}' allows $limit." \
        "Split the array or pack several tasks into each element."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_ELEMENTS` | `debug:10 gpu:500` | Space-separated queue:count pairs. |
| `DEFAULT_MAX_ELEMENTS` | `5000` | Limit for queues not listed. |

## Install

```
cp cap-array-size.sh $LSF_SERVERDIR/esub.maxarray
chmod 755 $LSF_SERVERDIR/esub.maxarray
# per job:        bsub -a maxarray ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="maxarray"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- Index lists with several comma-separated ranges are not parsed; such arrays pass unchecked.

{% endraw %}
