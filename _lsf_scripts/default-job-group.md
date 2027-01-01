---
layout: script
title: "Put every LSF job in a per-user job group"
seo_title: "Put every LSF job in a per-user job group"
description: "LSF esub that assigns jobs submitted without -g to a job group named after the user, so per-user job group limits and bulk operations apply."
summary: "Job groups let you cap running jobs per group and act on many jobs at once, but only jobs submitted with -g belong to one. This esub files every job under a per-user group automatically."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "LSF esub"
code_language: bash
filename: "default-job-group.sh"
download: /assets/lsf-scripts/default-job-group.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf job group default", "bsub -g automatic", "lsf job group limit per user", "lsf esub LSB_SUB2_JOB_GROUP"]
related:
  - { slug: default-project-from-group, title: "Set the LSF project from the user's Unix group" }
  - { slug: cap-user-priority, title: "Cap the priority users can give their own LSF jobs" }
  - { slug: throttle-submission-rate, title: "Throttle LSF job submissions per user per minute" }
  - { slug: default-run-limit-by-queue, title: "Set a default LSF run limit per queue" }
  - { slug: lock-project-on-bmod, title: "Lock the LSF project and user group after submission" }
---
{% raw %}
## What it does

- Skips jobs that already name a job group.
- Builds the group path from GROUP_PREFIX and the user name.
- Sets LSB_SUB2_JOB_GROUP in the modify file.

## The script

[Download default-job-group.sh](/assets/lsf-scripts/default-job-group.sh){: .download-link} 42 lines, Bash.

```bash
#!/bin/bash
# default-job-group.sh - Put every LSF job in a per-user job group
#
# Job groups let you cap running jobs per group and act on many jobs at once,
# but only jobs submitted with -g belong to one. This esub files every job
# under a per-user group automatically.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Parent job group. The job is placed in PREFIX/username.
GROUP_PREFIX="/users"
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

USER_NAME=$(id -un)

is_bmod && exit 0
[ -n "$(parm LSB_SUB2_JOB_GROUP)" ] && exit 0
modify LSB_SUB2_JOB_GROUP "$GROUP_PREFIX/$USER_NAME"
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `GROUP_PREFIX` | `/users` | Parent job group. The job is placed in PREFIX/username. |

## Install

```
cp default-job-group.sh $LSF_SERVERDIR/esub.jgroup
chmod 755 $LSF_SERVERDIR/esub.jgroup
# per job:        bsub -a jgroup ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="jgroup"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The esub only files the job under a group. Create the parent group and set its job limit with the job group commands for a cap to take effect.
- A cluster-wide default job group puts everyone in one group; the esub is what makes it per user.

{% endraw %}
