---
layout: script
title: "Cap the priority users can give their own LSF jobs"
seo_title: "Cap the priority users can give their own LSF jobs"
description: "LSF esub that clamps or rejects bsub -sp user priority values above a ceiling for ordinary users, leaving higher values to administrators."
summary: "With user-assigned job priority enabled, everyone soon submits at the maximum and the feature stops meaning anything. This esub keeps ordinary users below a ceiling so that higher values stay available for real urgency."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "LSF esub"
code_language: bash
filename: "cap-user-priority.sh"
download: /assets/lsf-scripts/cap-user-priority.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf bsub -sp limit", "lsf user priority cap", "lsf MAX_USER_PRIORITY", "lsf job priority abuse"]
related:
  - { slug: throttle-submission-rate, title: "Throttle LSF job submissions per user per minute" }
  - { slug: default-job-group, title: "Put every LSF job in a per-user job group" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large LSF jobs only outside business hours" }
  - { slug: block-suspended-users, title: "Block LSF submissions from suspended users" }
  - { slug: restrict-host-selection, title: "Stop LSF users pinning jobs to specific hosts" }
---
{% raw %}
## What it does

- Reads LSB_SUB2_JOB_PRIORITY from bsub -sp or bmod -sp.
- Leaves values at or below MAX_USER_PRIORITY alone.
- Clamps higher values to the ceiling, or rejects them when REJECT is 1.

## The script

[Download cap-user-priority.sh](/assets/lsf-scripts/cap-user-priority.sh){: .download-link} 59 lines, Bash.

```bash
#!/bin/bash
# cap-user-priority.sh - Cap the priority users can give their own LSF jobs
#
# With user-assigned job priority enabled, everyone soon submits at the
# maximum and the feature stops meaning anything. This esub keeps ordinary
# users below a ceiling so that higher values stay available for real urgency.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Highest -sp value an ordinary user may set.
MAX_USER_PRIORITY=50
# Set to 1 to reject instead of clamping.
REJECT=0
# Space-separated users who may set any priority.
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

prio=$(parm LSB_SUB2_JOB_PRIORITY)
[ -z "$prio" ] && exit 0
case "$prio" in *[!0-9]*) exit 0 ;; esac
in_list "$ADMINS" "$USER_NAME" && exit 0
[ "$prio" -le "$MAX_USER_PRIORITY" ] && exit 0
if [ "$REJECT" = 1 ]; then
    reject "Priorities above $MAX_USER_PRIORITY are reserved for administrators."
fi
modify LSB_SUB2_JOB_PRIORITY "$MAX_USER_PRIORITY"
echo "Priority lowered to $MAX_USER_PRIORITY (site maximum for users)." >&2
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_USER_PRIORITY` | `50` | Highest -sp value an ordinary user may set. |
| `REJECT` | `0` | Set to 1 to reject instead of clamping. |
| `ADMINS` | `lsfadmin` | Space-separated users who may set any priority. |

## Install

```
cp cap-user-priority.sh $LSF_SERVERDIR/esub.maxprio
chmod 755 $LSF_SERVERDIR/esub.maxprio
# per job:        bsub -a maxprio ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="maxprio"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- User-assigned priority only exists when MAX_USER_PRIORITY is set in lsb.params, and that value is the ceiling LSF itself enforces for ordinary users. Set the knob here lower than that.

{% endraw %}
