---
layout: script
title: "Check LSF projects against a membership file"
seo_title: "Check LSF projects against a membership file"
description: "LSF esub that accepts a job only if the submitter is listed as a member of the -P project in a flat file, and fills in the project when there is just one."
summary: "A format check does not stop a user charging work to another group's project. This esub checks membership against a file exported from your allocation database."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: accounting-projects
category_title: "Projects and accounting"
kind_label: "LSF esub"
code_language: bash
filename: "validate-project-membership.sh"
download: /assets/lsf-scripts/validate-project-membership.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf validate project", "lsf project membership esub", "lsf charge wrong project", "lsf allocation project check"]
related:
  - { slug: require-project, title: "Require a project on every LSF job" }
  - { slug: check-allocation-balance, title: "Reject LSF jobs that exceed the project's allocation" }
  - { slug: default-project-from-group, title: "Set the LSF project from the user's Unix group" }
  - { slug: lock-project-on-bmod, title: "Lock the LSF project and user group after submission" }
  - { slug: default-output-file, title: "Give LSF jobs an output file instead of mailing output" }
---
{% raw %}
## What it does

- Reads the membership file: one line per project followed by its users.
- If the job names a project, rejects unless the user is on that line.
- If none is named and the user belongs to exactly one project, sets it; otherwise asks the user to choose.

## The script

[Download validate-project-membership.sh](/assets/lsf-scripts/validate-project-membership.sh){: .download-link} 71 lines, Bash.

```bash
#!/bin/bash
# validate-project-membership.sh - Check LSF projects against a membership file
#
# A format check does not stop a user charging work to another group's
# project. This esub checks membership against a file exported from your
# allocation database.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Text file of 'project: user1 user2 ...' lines, readable by all users.
MEMBERSHIP_FILE="/shared/lsf/site/project_members"
# Accept jobs when the file is unreadable (1) or reject them (0).
FAIL_OPEN=1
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
# bmod and brestart also run esubs; their parameter file holds only the
# options being changed, so "option is missing" checks must skip them.
is_bmod() {
    [ "$(parm LSB_SUB_MODIFY)" = "Y" ] || [ "$(parm LSB_SUB_RESTART)" = "Y" ]
}
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

USER_NAME=$(id -un)

is_bmod && exit 0
if [ ! -r "$MEMBERSHIP_FILE" ]; then
    [ "$FAIL_OPEN" = 1 ] && exit 0
    reject "Project membership data is unavailable; try again later."
fi
mine=$(sed 's/#.*//' "$MEMBERSHIP_FILE" | awk -F: -v u="$USER_NAME" '
    NF >= 2 { n = split($2, users, " "); for (i = 1; i <= n; i++) if (users[i] == u) { gsub(/ /, "", $1); print $1 } }' | tr '\n' ' ')
mine=${mine% }
project=$(parm LSB_SUB_PROJECT_NAME)
if [ -n "$project" ] && [ "$project" != "default" ]; then
    in_list "$mine" "$project" && exit 0
    reject "You are not a member of project '$project'. Your projects: ${mine:-none}"
fi
set -- $mine
case $# in
    0) reject "You do not belong to any project; contact the administrators." ;;
    1) modify LSB_SUB_PROJECT_NAME "$1" ;;
    *) reject "You belong to several projects ($mine). Choose one with bsub -P." ;;
esac
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MEMBERSHIP_FILE` | `/shared/lsf/site/project_members` | Text file of 'project: user1 user2 ...' lines, readable by all users. |
| `FAIL_OPEN` | `1` | Accept jobs when the file is unreadable (1) or reject them (0). |

## Install

```
cp validate-project-membership.sh $LSF_SERVERDIR/esub.projmem
chmod 755 $LSF_SERVERDIR/esub.projmem
# per job:        bsub -a projmem ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="projmem"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The file must be readable by every user because the esub runs as the submitter, so do not put anything confidential in it.
- A user can bypass a client-side check; reconcile lsb.acct against membership in your reports.

{% endraw %}
