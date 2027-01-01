---
layout: script
title: "Stop LSF users requesting admin-only resources"
seo_title: "Stop LSF users requesting admin-only resources"
description: "LSF esub that rejects -R strings mentioning resources reserved for administrators, such as maintenance flags or benchmark-only host tags."
summary: "Boolean resources used to tag special hosts, and shared resources used for internal bookkeeping, are visible to every user in lsinfo. This esub stops users selecting or reserving the ones you mark as reserved."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "block-reserved-resources-in-resreq.sh"
download: /assets/lsf-scripts/block-reserved-resources-in-resreq.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf restrict resource requirement", "lsf esub LSB_SUB_RES_REQ check", "lsf admin only resource", "lsf bsub -R policy"]
related:
  - { slug: restrict-host-selection, title: "Stop LSF users pinning jobs to specific hosts" }
  - { slug: require-license-rusage, title: "Add missing license reservations to LSF jobs" }
  - { slug: require-gpu-option-syntax, title: "Require bsub -gpu instead of raw ngpus rusage strings" }
  - { slug: require-run-limit, title: "Require a run limit on every LSF job" }
  - { slug: cap-user-priority, title: "Cap the priority users can give their own LSF jobs" }
---
{% raw %}
## What it does

- Reads the -R resource requirement string.
- Searches it for each name in RESERVED_RESOURCES as a whole word.
- Rejects the job on a match unless the user is exempt.

## The script

[Download block-reserved-resources-in-resreq.sh](/assets/lsf-scripts/block-reserved-resources-in-resreq.sh){: .download-link} 55 lines, Bash.

```bash
#!/bin/bash
# block-reserved-resources-in-resreq.sh - Stop LSF users requesting admin-only resources
#
# Boolean resources used to tag special hosts, and shared resources used for
# internal bookkeeping, are visible to every user in lsinfo. This esub stops
# users selecting or reserving the ones you mark as reserved.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated resource names users may not mention in -R.
RESERVED_RESOURCES="maint bench_only admin_lic"
# Space-separated users who may use them.
EXEMPT_USERS="lsfadmin"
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

USER_NAME=$(id -un)

resreq=$(parm LSB_SUB_RES_REQ)
[ -z "$resreq" ] && exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
for name in $RESERVED_RESOURCES; do
    if printf '%s' "$resreq" | grep -Eq "(^|[^A-Za-z0-9_])${name}([^A-Za-z0-9_]|\$)"; then
        reject "Resource '$name' is reserved for administrators and cannot be used in -R."
    fi
done
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `RESERVED_RESOURCES` | `maint bench_only admin_lic` | Space-separated resource names users may not mention in -R. |
| `EXEMPT_USERS` | `lsfadmin` | Space-separated users who may use them. |

## Install

```
cp block-reserved-resources-in-resreq.sh $LSF_SERVERDIR/esub.resguard
chmod 755 $LSF_SERVERDIR/esub.resguard
# per job:        bsub -a resguard ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="resguard"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
