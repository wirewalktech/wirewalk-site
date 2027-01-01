---
layout: script
title: "Keep LSF jobs in the SMP queue on one host"
seo_title: "Keep LSF jobs in the SMP queue on one host"
description: "LSF esub that adds span[hosts=1] to multi-slot jobs in threaded queues when the user gave no span, so OpenMP jobs are not split across hosts."
summary: "A threaded program submitted with -n 16 and no span can be given slots on several hosts, where it runs 16 threads on the first host's 4 slots. This esub pins multi-slot jobs in SMP queues to one host."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "require-single-host-span.sh"
download: /assets/lsf-scripts/require-single-host-span.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf span hosts=1", "lsf openmp job split across hosts", "lsf threaded job esub", "bsub -n single host"]
related:
  - { slug: cap-slots-per-job, title: "Cap the slots a single LSF job can request" }
  - { slug: set-thread-count-from-slots, title: "Set OMP_NUM_THREADS from the LSF slot count" }
  - { slug: route-by-slot-count, title: "Route LSF jobs by slot count" }
  - { slug: restrict-submit-hosts, title: "Allow LSF job submission only from login hosts" }
  - { slug: require-gpu-request-in-gpu-queue, title: "Keep CPU-only jobs out of the LSF GPU queue" }
---
{% raw %}
## What it does

- Applies to queues in SMP_QUEUES when more than one slot is requested.
- Leaves the job alone if its -R string already has a span section.
- Otherwise appends span[hosts=1] to the resource requirement; rejects requests larger than the biggest host.

## The script

[Download require-single-host-span.sh](/assets/lsf-scripts/require-single-host-span.sh){: .download-link} 59 lines, Bash.

```bash
#!/bin/bash
# require-single-host-span.sh - Keep LSF jobs in the SMP queue on one host
#
# A threaded program submitted with -n 16 and no span can be given slots on
# several hosts, where it runs 16 threads on the first host's 4 slots. This
# esub pins multi-slot jobs in SMP queues to one host.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues for shared-memory jobs.
SMP_QUEUES="smp threaded"
# Slots on the largest host; bigger single-host requests are rejected.
MAX_HOST_SLOTS=128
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
in_list "$SMP_QUEUES" "$queue" || exit 0
n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) exit 0 ;; esac
[ "${n:-1}" -le 1 ] && exit 0
if [ "$n" -gt "$MAX_HOST_SLOTS" ]; then
    reject "Queue '$queue' runs each job on one host; -n $n is more than the" \
        "largest host has ($MAX_HOST_SLOTS)."
fi
resreq=$(parm LSB_SUB_RES_REQ)
case "$resreq" in
    *span\[*) exit 0 ;;
esac
modify LSB_SUB_RES_REQ "${resreq:+$resreq }span[hosts=1]"
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SMP_QUEUES` | `smp threaded` | Space-separated queues for shared-memory jobs. |
| `MAX_HOST_SLOTS` | `128` | Slots on the largest host; bigger single-host requests are rejected. |

## Install

```
cp require-single-host-span.sh $LSF_SERVERDIR/esub.span
chmod 755 $LSF_SERVERDIR/esub.span
# per job:        bsub -a span ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="span"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- A span section in the queue's own RES_REQ does this without an esub for every job in the queue; the esub is for queues that take both kinds of job or where you want the size check.
- Compound and alternative resource requirement strings are not handled; the esub appends to the string as written.

{% endraw %}
