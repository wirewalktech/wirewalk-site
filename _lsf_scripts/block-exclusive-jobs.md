---
layout: script
title: "Block bsub -x exclusive jobs outside chosen LSF queues"
seo_title: "Block bsub -x exclusive jobs outside chosen LSF queues"
description: "LSF esub that rejects exclusive execution requests (bsub -x) except in queues meant for whole-host work, so small jobs cannot hold entire hosts."
summary: "A one-slot job submitted with -x occupies a whole host while accounting shows one slot. This esub allows exclusive execution only in the queues designed for it."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "block-exclusive-jobs.sh"
download: /assets/lsf-scripts/block-exclusive-jobs.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf bsub -x restrict", "lsf exclusive job policy", "lsf EXCLUSIVE queue", "lsf small job whole host"]
related:
  - { slug: restrict-host-selection, title: "Stop LSF users pinning jobs to specific hosts" }
  - { slug: cap-slots-per-job, title: "Cap the slots a single LSF job can request" }
  - { slug: require-single-host-span, title: "Keep LSF jobs in the SMP queue on one host" }
  - { slug: block-bmod-run-limit-increase, title: "Stop LSF users changing run limits with bmod" }
  - { slug: route-by-run-limit, title: "Route LSF jobs to short, normal or long queues by run limit" }
---
{% raw %}
## What it does

- Checks LSB_SUB_EXCLUSIVE in the parameter file.
- Accepts the job when the flag is absent or the queue is in EXCLUSIVE_QUEUES.
- Rejects otherwise and names the queues where -x is allowed.

## The script

[Download block-exclusive-jobs.sh](/assets/lsf-scripts/block-exclusive-jobs.sh){: .download-link} 46 lines, Bash.

```bash
#!/bin/bash
# block-exclusive-jobs.sh - Block bsub -x exclusive jobs outside chosen LSF queues
#
# A one-slot job submitted with -x occupies a whole host while accounting
# shows one slot. This esub allows exclusive execution only in the queues
# designed for it.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues where bsub -x is allowed.
EXCLUSIVE_QUEUES="wholehost benchmark"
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

[ "$(parm LSB_SUB_EXCLUSIVE)" = "Y" ] || exit 0
queue=$(parm LSB_SUB_QUEUE)
in_list "$EXCLUSIVE_QUEUES" "$queue" && exit 0
reject "Exclusive jobs (bsub -x) are only allowed in: $EXCLUSIVE_QUEUES"
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `EXCLUSIVE_QUEUES` | `wholehost benchmark` | Space-separated queues where bsub -x is allowed. |

## Install

```
cp block-exclusive-jobs.sh $LSF_SERVERDIR/esub.noexcl
chmod 755 $LSF_SERVERDIR/esub.noexcl
# per job:        bsub -a noexcl ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="noexcl"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- LSF only honors -x in queues configured with EXCLUSIVE=Y, so on many clusters the queue setting already does this; the esub adds the explanation.

{% endraw %}
