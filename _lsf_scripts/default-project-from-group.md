---
layout: script
title: "Set the LSF project from the user's Unix group"
seo_title: "Set the LSF project from the user's Unix group"
description: "LSF esub that fills in -P with a project derived from the submitter's primary Unix group when none was given, so accounting never shows 'default'."
summary: "Jobs submitted without -P are recorded under the project named default and drop out of per-project reports. This esub assigns a project from the user's primary group."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "LSF esub"
code_language: bash
filename: "default-project-from-group.sh"
download: /assets/lsf-scripts/default-project-from-group.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf default project", "bsub -P default esub", "lsf project from unix group", "lsf accounting project default"]
related:
  - { slug: require-project, title: "Require a project on every LSF job" }
  - { slug: validate-project-membership, title: "Check LSF projects against a membership file" }
  - { slug: default-job-group, title: "Put every LSF job in a per-user job group" }
  - { slug: default-core-limit-zero, title: "Disable core dumps for LSF jobs by default" }
  - { slug: lock-project-on-bmod, title: "Lock the LSF project and user group after submission" }
---
{% raw %}
## What it does

- Leaves jobs that name a project untouched.
- Looks up the user's primary group in the GROUP_PROJECTS table.
- Sets LSB_SUB_PROJECT_NAME to the mapped project, or to the group name when USE_GROUP_NAME is 1.

## The script

[Download default-project-from-group.sh](/assets/lsf-scripts/default-project-from-group.sh){: .download-link} 57 lines, Bash.

```bash
#!/bin/bash
# default-project-from-group.sh - Set the LSF project from the user's Unix group
#
# Jobs submitted without -P are recorded under the project named default and
# drop out of per-project reports. This esub assigns a project from the user's
# primary group.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated unixgroup:project pairs.
GROUP_PROJECTS="chem:proj123 physics:proj456"
# For groups not in the table, use the group name as the project.
USE_GROUP_NAME=1
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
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
# Look up KEY in a "key:value key:value" table, else print the default.
lookup() {
    for kv in $1; do
        if [ "${kv%%:*}" = "$2" ]; then echo "${kv#*:}"; return; fi
    done
    echo "$3"
}

is_bmod && exit 0
current=$(parm LSB_SUB_PROJECT_NAME)
if [ -n "$current" ] && [ "$current" != "default" ]; then
    exit 0
fi
group=$(id -gn)
project=$(lookup "$GROUP_PROJECTS" "$group" "")
if [ -z "$project" ] && [ "$USE_GROUP_NAME" = 1 ]; then
    project=$group
fi
[ -n "$project" ] && modify LSB_SUB_PROJECT_NAME "$project"
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `GROUP_PROJECTS` | `chem:proj123 physics:proj456` | Space-separated unixgroup:project pairs. |
| `USE_GROUP_NAME` | `1` | For groups not in the table, use the group name as the project. |

## Install

```
cp default-project-from-group.sh $LSF_SERVERDIR/esub.defproj
chmod 755 $LSF_SERVERDIR/esub.defproj
# per job:        bsub -a defproj ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="defproj"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
