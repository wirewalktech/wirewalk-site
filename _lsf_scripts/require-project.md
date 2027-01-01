---
layout: script
title: "Require a project on every LSF job"
seo_title: "Require a project on every LSF job"
description: "LSF esub that rejects bsub without -P, or with the placeholder project, and optionally checks the name against a pattern, so all usage is attributable."
summary: "Usage recorded under the default project cannot be charged or reported. This esub makes the project mandatory and checks that it looks like one of yours."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: accounting-projects
category_title: "Projects and accounting"
kind_label: "LSF esub"
code_language: bash
filename: "require-project.sh"
download: /assets/lsf-scripts/require-project.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf require project", "bsub -P mandatory", "lsf esub project check", "lsf accounting project enforce"]
related:
  - { slug: validate-project-membership, title: "Check LSF projects against a membership file" }
  - { slug: default-project-from-group, title: "Set the LSF project from the user's Unix group" }
  - { slug: lock-project-on-bmod, title: "Lock the LSF project and user group after submission" }
  - { slug: check-allocation-balance, title: "Reject LSF jobs that exceed the project's allocation" }
---
{% raw %}
## What it does

- Reads LSB_SUB_PROJECT_NAME from the parameter file.
- Rejects new submissions where it is missing or equal to the placeholder.
- Rejects names that do not match PROJECT_PATTERN.

## The script

[Download require-project.sh](/assets/lsf-scripts/require-project.sh){: .download-link} 61 lines, Bash.

```bash
#!/bin/bash
# require-project.sh - Require a project on every LSF job
#
# Usage recorded under the default project cannot be charged or reported. This
# esub makes the project mandatory and checks that it looks like one of yours.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Extended regular expression a project name must match. Empty accepts any
# name.
PROJECT_PATTERN="^[a-z]+[0-9]{3,6}$"
# Project LSF records when none is given.
PLACEHOLDER="default"
# Space-separated queues that do not need a project.
EXEMPT_QUEUES="debug"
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

is_bmod && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
project=$(parm LSB_SUB_PROJECT_NAME)
if [ -z "$project" ] || [ "$project" = "$PLACEHOLDER" ]; then
    reject "No project given. Submit with: bsub -P <project> ..."
fi
if [ -n "$PROJECT_PATTERN" ] && ! printf '%s' "$project" | grep -Eq "$PROJECT_PATTERN"; then
    reject "Project '$project' is not a valid project name."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `PROJECT_PATTERN` | `^[a-z]+[0-9]{3,6}$` | Extended regular expression a project name must match. Empty accepts any name. |
| `PLACEHOLDER` | `default` | Project LSF records when none is given. |
| `EXEMPT_QUEUES` | `debug` | Space-separated queues that do not need a project. |

## Install

```
cp require-project.sh $LSF_SERVERDIR/esub.needproj
chmod 755 $LSF_SERVERDIR/esub.needproj
# per job:        bsub -a needproj ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="needproj"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- A default project can also come from cluster configuration or the user's environment; check on your version whether such a value appears in the parameter file before making the esub mandatory.

{% endraw %}
