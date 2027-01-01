---
layout: script
title: "Require bsub -gpu instead of raw ngpus rusage strings"
seo_title: "Require bsub -gpu instead of raw ngpus rusage strings"
description: "LSF esub that rejects GPU requests written as rusage[ngpus_physical=...] in -R and asks for the bsub -gpu option, which LSF can schedule and account fully."
summary: "GPU requests hidden in a -R rusage string bypass the -gpu handling that sets exclusivity, MPS and GPU affinity, and other policy scripts cannot read them reliably. This esub asks users to use -gpu."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "LSF esub"
code_language: bash
filename: "require-gpu-option-syntax.sh"
download: /assets/lsf-scripts/require-gpu-option-syntax.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf ngpus_physical vs -gpu", "lsf gpu request syntax", "lsf LSB_GPU_NEW_SYNTAX", "lsf rusage ngpus reject"]
related:
  - { slug: cap-gpus-per-job, title: "Cap the GPUs one LSF job can request" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route LSF jobs that request GPUs to the GPU queue" }
  - { slug: block-reserved-resources-in-resreq, title: "Stop LSF users requesting admin-only resources" }
  - { slug: kill-leftover-gpu-processes, title: "Kill an LSF job's leftover GPU processes" }
  - { slug: block-exclusive-jobs, title: "Block bsub -x exclusive jobs outside chosen LSF queues" }
---
{% raw %}
## What it does

- Searches the -R string for ngpus_physical, ngpus_shared or ngpus_excl_p in a rusage section.
- Rejects the job with the equivalent -gpu syntax.
- Accepts jobs that use -gpu, and everything in queues listed as exempt.

## The script

[Download require-gpu-option-syntax.sh](/assets/lsf-scripts/require-gpu-option-syntax.sh){: .download-link} 51 lines, Bash.

```bash
#!/bin/bash
# require-gpu-option-syntax.sh - Require bsub -gpu instead of raw ngpus rusage strings
#
# GPU requests hidden in a -R rusage string bypass the -gpu handling that sets
# exclusivity, MPS and GPU affinity, and other policy scripts cannot read them
# reliably. This esub asks users to use -gpu.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues where rusage-style GPU requests are still accepted.
EXEMPT_QUEUES=""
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

resreq=$(parm LSB_SUB_RES_REQ)
case "$resreq" in
    *ngpus_physical*|*ngpus_shared*|*ngpus_excl_p*) ;;
    *) exit 0 ;;
esac
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
n=$(printf '%s' "$resreq" | sed -n 's/.*ngpus_[a-z_]*= *\([0-9][0-9]*\).*/\1/p')
reject "Request GPUs with the -gpu option, not in -R. For example:" \
    "bsub -gpu \"num=${n:-1}\" ..."
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `EXEMPT_QUEUES` | `` | Space-separated queues where rusage-style GPU requests are still accepted. |

## Install

```
cp require-gpu-option-syntax.sh $LSF_SERVERDIR/esub.gpusyntax
chmod 755 $LSF_SERVERDIR/esub.gpusyntax
# per job:        bsub -a gpusyntax ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="gpusyntax"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The -gpu option needs LSF 10.1 Fix Pack 6 or later with LSB_GPU_NEW_SYNTAX enabled. On older clusters rusage is the only way to ask for GPUs, so do not install this there.

{% endraw %}
