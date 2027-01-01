---
layout: script
title: "Block job arrays in selected LSF queues"
seo_title: "Block job arrays in selected LSF queues"
description: "LSF esub that rejects job array submissions in queues meant for single sessions, such as interactive, debug or visualization queues."
summary: "Debug and interactive queues promise a fast start for one small job per person. A job array submitted there takes every slot and removes that promise for everyone else."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: arrays-interactive
category_title: "Job arrays and interactive jobs"
kind_label: "LSF esub"
code_language: bash
filename: "block-arrays-in-queues.sh"
download: /assets/lsf-scripts/block-arrays-in-queues.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf no arrays in debug queue", "lsf block job arrays", "lsf array policy queue", "lsf esub job name array"]
related:
  - { slug: cap-array-size, title: "Cap the size of LSF job arrays per queue" }
  - { slug: default-array-slot-limit, title: "Give LSF job arrays a default concurrency limit" }
  - { slug: route-interactive-jobs, title: "Route interactive LSF jobs to the interactive queue" }
  - { slug: cap-interactive-run-limit, title: "Cap and default the run limit of interactive LSF jobs" }
  - { slug: block-exclusive-jobs, title: "Block bsub -x exclusive jobs outside chosen LSF queues" }
---
{% raw %}
## What it does

- Checks whether LSB_SUB_JOB_NAME carries an array index list.
- Rejects the job if its queue is in NO_ARRAY_QUEUES.
- Accepts everything else.

## The script

[Download block-arrays-in-queues.sh](/assets/lsf-scripts/block-arrays-in-queues.sh){: .download-link} 48 lines, Bash.

```bash
#!/bin/bash
# block-arrays-in-queues.sh - Block job arrays in selected LSF queues
#
# Debug and interactive queues promise a fast start for one small job per
# person. A job array submitted there takes every slot and removes that
# promise for everyone else.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues that do not accept job arrays.
NO_ARRAY_QUEUES="debug interactive viz"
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
in_list "$NO_ARRAY_QUEUES" "$queue" || exit 0
case "$(parm LSB_SUB_JOB_NAME)" in
    *\[*\]*) reject "Job arrays are not accepted in queue '$queue'." ;;
esac
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `NO_ARRAY_QUEUES` | `debug interactive viz` | Space-separated queues that do not accept job arrays. |

## Install

```
cp block-arrays-in-queues.sh $LSF_SERVERDIR/esub.noarray
chmod 755 $LSF_SERVERDIR/esub.noarray
# per job:        bsub -a noarray ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="noarray"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
