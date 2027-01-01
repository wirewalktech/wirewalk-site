---
layout: script
title: "Throttle LSF job submissions per user per minute"
seo_title: "Throttle LSF job submissions per user per minute"
description: "LSF esub that counts a user's recent bsub calls in a small state file and rejects submissions above a per-minute rate, pointing to job arrays."
summary: "A shell loop that calls bsub ten thousand times slows mbatchd for everyone. This esub catches runaway loops by limiting how many submissions a user can make per minute."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "LSF esub"
code_language: bash
filename: "throttle-submission-rate.sh"
download: /assets/lsf-scripts/throttle-submission-rate.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf bsub loop overload", "lsf submission rate limit", "lsf throttle bsub", "lsf mbatchd slow many submissions"]
related:
  - { slug: cap-array-size, title: "Cap the size of LSF job arrays per queue" }
  - { slug: cap-user-priority, title: "Cap the priority users can give their own LSF jobs" }
  - { slug: block-suspended-users, title: "Block LSF submissions from suspended users" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large LSF jobs only outside business hours" }
  - { slug: default-project-from-group, title: "Set the LSF project from the user's Unix group" }
---
{% raw %}
## What it does

- Keeps one state file per user with the timestamps of recent submissions.
- Drops entries older than WINDOW_SECONDS and counts the rest.
- Rejects when the count has reached MAX_PER_WINDOW; otherwise appends the current time.

## The script

[Download throttle-submission-rate.sh](/assets/lsf-scripts/throttle-submission-rate.sh){: .download-link} 70 lines, Bash.

```bash
#!/bin/bash
# throttle-submission-rate.sh - Throttle LSF job submissions per user per minute
#
# A shell loop that calls bsub ten thousand times slows mbatchd for everyone.
# This esub catches runaway loops by limiting how many submissions a user can
# make per minute.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Submissions allowed per user per window.
MAX_PER_WINDOW=60
# Length of the window.
WINDOW_SECONDS=60
# Directory for per-user state files on the submission host. Create it with
# mode 1777.
STATE_DIR="/var/tmp/lsf_submit_rate"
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

USER_NAME=$(id -un)

is_bmod && exit 0
[ -d "$STATE_DIR" ] && [ -w "$STATE_DIR" ] || exit 0
state="$STATE_DIR/$USER_NAME"
now=$(date +%s)
recent=""
count=0
if [ -r "$state" ]; then
    while read -r stamp; do
        case "$stamp" in ''|*[!0-9]*) continue ;; esac
        if [ $((now - stamp)) -lt "$WINDOW_SECONDS" ]; then
            recent="$recent$stamp
"
            count=$((count + 1))
        fi
    done < "$state"
fi
if [ "$count" -ge "$MAX_PER_WINDOW" ]; then
    reject "Too many submissions: $count in the last $WINDOW_SECONDS seconds." \
        "Use a job array (bsub -J \"name[1-N]\") for many similar jobs."
fi
printf '%s%s\n' "$recent" "$now" > "$state"
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_PER_WINDOW` | `60` | Submissions allowed per user per window. |
| `WINDOW_SECONDS` | `60` | Length of the window. |
| `STATE_DIR` | `/var/tmp/lsf_submit_rate` | Directory for per-user state files on the submission host. Create it with mode 1777. |

## Install

```
cp throttle-submission-rate.sh $LSF_SERVERDIR/esub.rate
chmod 755 $LSF_SERVERDIR/esub.rate
# per job:        bsub -a rate ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="rate"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The state file belongs to the user, who can delete it. This stops accidental loops, which is the common case, not deliberate flooding.
- State is per submission host; a user on two login hosts gets two allowances.

{% endraw %}
