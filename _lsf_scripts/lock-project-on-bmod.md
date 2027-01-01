---
layout: script
title: "Lock the LSF project and user group after submission"
seo_title: "Lock the LSF project and user group after submission"
description: "LSF esub that rejects bmod requests which change a job's project or user group, so charges cannot be moved to another account after the fact."
summary: "Checking the project at submission means little if bmod -P can swap it afterwards. This esub freezes the charging options for everyone except the administrators you list."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: accounting-projects
category_title: "Projects and accounting"
kind_label: "LSF esub"
code_language: bash
filename: "lock-project-on-bmod.sh"
download: /assets/lsf-scripts/lock-project-on-bmod.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf bmod -P restrict", "lsf lock project after submit", "lsf esub bmod check", "lsf change project running job"]
related:
  - { slug: require-project, title: "Require a project on every LSF job" }
  - { slug: block-bmod-run-limit-increase, title: "Stop LSF users changing run limits with bmod" }
  - { slug: validate-project-membership, title: "Check LSF projects against a membership file" }
  - { slug: check-allocation-balance, title: "Reject LSF jobs that exceed the project's allocation" }
  - { slug: default-project-from-group, title: "Set the LSF project from the user's Unix group" }
---
{% raw %}
## What it does

- Acts only on bmod requests.
- Checks whether the request carries a project or a user group.
- Rejects it unless the user is in ADMINS.

## The script

[Download lock-project-on-bmod.sh](/assets/lsf-scripts/lock-project-on-bmod.sh){: .download-link} 55 lines, Bash.

```bash
#!/bin/bash
# lock-project-on-bmod.sh - Lock the LSF project and user group after submission
#
# Checking the project at submission means little if bmod -P can swap it
# afterwards. This esub freezes the charging options for everyone except the
# administrators you list.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated users allowed to change project and user group.
ADMINS="lsfadmin"
# Also lock bmod -G.
LOCK_USER_GROUP=1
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
in_list "$ADMINS" "$USER_NAME" && exit 0
if [ -n "$(parm LSB_SUB_PROJECT_NAME)" ]; then
    reject "The project of a submitted job cannot be changed. Kill and resubmit the job."
fi
if [ "$LOCK_USER_GROUP" = 1 ] && [ -n "$(parm LSB_SUB_USER_GROUP)" ]; then
    reject "The user group of a submitted job cannot be changed. Kill and resubmit the job."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ADMINS` | `lsfadmin` | Space-separated users allowed to change project and user group. |
| `LOCK_USER_GROUP` | `1` | Also lock bmod -G. |

## Install

```
cp lock-project-on-bmod.sh $LSF_SERVERDIR/esub.lockproj
chmod 755 $LSF_SERVERDIR/esub.lockproj
# per job:        bsub -a lockproj ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="lockproj"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
