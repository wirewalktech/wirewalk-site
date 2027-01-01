---
layout: script
title: "Freeze LSF job submission with a flag file"
seo_title: "Freeze LSF job submission with a flag file"
description: "LSF esub that rejects all new submissions while a flag file exists and shows users the message written in it, for outages and upgrades."
summary: "During a filesystem outage or an upgrade you want to stop new jobs arriving without shutting down mbatchd or closing every queue. Creating one file turns submissions off, and its first line tells users why."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: reservations-maintenance
category_title: "Reservations and maintenance windows"
kind_label: "LSF esub"
code_language: bash
filename: "submission-freeze-switch.sh"
download: /assets/lsf-scripts/submission-freeze-switch.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf disable job submission", "lsf stop bsub during maintenance", "lsf close all queues", "lsf outage message users"]
related:
  - { slug: hold-jobs-crossing-maintenance, title: "Keep LSF jobs from running into a maintenance window" }
  - { slug: block-suspended-users, title: "Block LSF submissions from suspended users" }
  - { slug: restrict-submit-hosts, title: "Allow LSF job submission only from login hosts" }
  - { slug: default-output-file, title: "Give LSF jobs an output file instead of mailing output" }
---
{% raw %}
## What it does

- Checks whether FLAG_FILE exists.
- If it does, rejects the submission with the first line of the file, or a default message.
- Lets exempt users and queues through, and always lets bmod requests pass.

## The script

[Download submission-freeze-switch.sh](/assets/lsf-scripts/submission-freeze-switch.sh){: .download-link} 62 lines, Bash.

```bash
#!/bin/bash
# submission-freeze-switch.sh - Freeze LSF job submission with a flag file
#
# During a filesystem outage or an upgrade you want to stop new jobs arriving
# without shutting down mbatchd or closing every queue. Creating one file
# turns submissions off, and its first line tells users why.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Submissions are refused while this file exists. It must be visible on every
# submission host.
FLAG_FILE="/shared/lsf/site/NOSUBMIT"
# Message used when the flag file is empty.
DEFAULT_MESSAGE="Job submission is temporarily disabled for maintenance."
# Space-separated users who can still submit.
EXEMPT_USERS="lsfadmin"
# Space-separated queues that stay open.
EXEMPT_QUEUES="admin"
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

[ -e "$FLAG_FILE" ] || exit 0
is_bmod && exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
message=$(head -n 1 "$FLAG_FILE" 2>/dev/null)
reject "${message:-$DEFAULT_MESSAGE}"
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `FLAG_FILE` | `/shared/lsf/site/NOSUBMIT` | Submissions are refused while this file exists. It must be visible on every submission host. |
| `DEFAULT_MESSAGE` | `Job submission is temporarily disabled for maintenance.` | Message used when the flag file is empty. |
| `EXEMPT_USERS` | `lsfadmin` | Space-separated users who can still submit. |
| `EXEMPT_QUEUES` | `admin` | Space-separated queues that stay open. |

## Install

```
cp submission-freeze-switch.sh $LSF_SERVERDIR/esub.freeze
chmod 755 $LSF_SERVERDIR/esub.freeze
# per job:        bsub -a freeze ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="freeze"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- Closing the queues with badmin is the server-side way to stop submissions; the flag file is quicker to flip and carries a message.

{% endraw %}
