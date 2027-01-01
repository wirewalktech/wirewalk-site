---
layout: script
title: "Stop LSF users changing run limits with bmod"
seo_title: "Stop LSF users changing run limits with bmod"
description: "LSF esub that rejects bmod requests which set or reset the run limit for anyone but administrators, closing the way around submission-time limits."
summary: "Limits checked at submission can be undone a minute later with bmod -W. This esub refuses run limit changes through bmod except from the administrators you list."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "block-bmod-run-limit-increase.sh"
download: /assets/lsf-scripts/block-bmod-run-limit-increase.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf bmod -W restrict", "lsf users extend run limit", "lsf esub LSB_SUB_MODIFY", "lsf lock job limits after submit"]
related:
  - { slug: cap-run-limit-by-queue, title: "Cap the LSF run limit per queue with a clear message" }
  - { slug: lock-project-on-bmod, title: "Lock the LSF project and user group after submission" }
  - { slug: require-run-limit, title: "Require a run limit on every LSF job" }
  - { slug: cap-deferred-start-time, title: "Limit how far ahead LSF jobs can be scheduled to start" }
  - { slug: cap-user-priority, title: "Cap the priority users can give their own LSF jobs" }
---
{% raw %}
## What it does

- Acts only when LSB_SUB_MODIFY is Y, which marks a bmod request.
- Checks whether the request carries LSB_SUB_RLIMIT_RUN, including a reset.
- Rejects it unless the user is in ADMINS.

## The script

[Download block-bmod-run-limit-increase.sh](/assets/lsf-scripts/block-bmod-run-limit-increase.sh){: .download-link} 48 lines, Bash.

```bash
#!/bin/bash
# block-bmod-run-limit-increase.sh - Stop LSF users changing run limits with bmod
#
# Limits checked at submission can be undone a minute later with bmod -W. This
# esub refuses run limit changes through bmod except from the administrators
# you list.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated users allowed to change run limits with bmod.
ADMINS="lsfadmin"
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

[ "$(parm LSB_SUB_MODIFY)" = "Y" ] || exit 0
[ -z "$(parm LSB_SUB_RLIMIT_RUN)" ] && exit 0
in_list "$ADMINS" "$USER_NAME" && exit 0
reject "The run limit of a submitted job can only be changed by an administrator."
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ADMINS` | `lsfadmin` | Space-separated users allowed to change run limits with bmod. |

## Install

```
cp block-bmod-run-limit-increase.sh $LSF_SERVERDIR/esub.nobmodw
chmod 755 $LSF_SERVERDIR/esub.nobmodw
# per job:        bsub -a nobmodw ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="nobmodw"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The esub cannot see the job's current run limit, so it blocks decreases as well as increases.
- bmod runs the esubs named in LSB_ESUB_METHOD; an esub requested per job with bsub -a is not applied to later bmod calls unless the user repeats -a.

{% endraw %}
