---
layout: script
title: "Block LSF submissions from suspended users"
seo_title: "Block LSF submissions from suspended users"
description: "LSF esub that rejects jobs from users listed in a suspension file and shows each the reason recorded for them, with optional expiry dates."
summary: "When an account is suspended from the batch system the user should see why, not a bare permission error. This esub reads a small file of suspended users, reasons and optional end dates."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: priority-fairness
category_title: "Priority and fairness guards"
kind_label: "LSF esub"
code_language: bash
filename: "block-suspended-users.sh"
download: /assets/lsf-scripts/block-suspended-users.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf block user", "lsf suspend user submissions", "lsf ban user esub", "lsf deny user with message"]
related:
  - { slug: block-root-submissions, title: "Block root and system accounts from submitting LSF jobs" }
  - { slug: submission-freeze-switch, title: "Freeze LSF job submission with a flag file" }
  - { slug: throttle-submission-rate, title: "Throttle LSF job submissions per user per minute" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large LSF jobs only outside business hours" }
  - { slug: restrict-host-selection, title: "Stop LSF users pinning jobs to specific hosts" }
---
{% raw %}
## What it does

- Looks for a line in the suspension file that starts with the user's name.
- Ignores the entry if its expiry date has passed.
- Rejects the submission with the reason text from the file.

## The script

[Download block-suspended-users.sh](/assets/lsf-scripts/block-suspended-users.sh){: .download-link} 45 lines, Bash.

```bash
#!/bin/bash
# block-suspended-users.sh - Block LSF submissions from suspended users
#
# When an account is suspended from the batch system the user should see why,
# not a bare permission error. This esub reads a small file of suspended
# users, reasons and optional end dates.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Lines of 'user YYYY-MM-DD|- reason text'. '-' means no expiry.
SUSPEND_FILE="/shared/lsf/site/suspended_users"
# Who to contact, shown in the message.
CONTACT="the administrators"
# ------------------------------------------------------------ END CONFIG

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

USER_NAME=$(id -un)

[ -r "$SUSPEND_FILE" ] || exit 0
today=$(date +%Y-%m-%d)
while read -r user until reason; do
    [ "$user" = "$USER_NAME" ] || continue
    if [ "$until" != "-" ] && [ "$until" \< "$today" ]; then
        continue
    fi
    reject "Your account is suspended from submitting jobs: ${reason:-no reason recorded}." \
        "Contact $CONTACT."
done < "$SUSPEND_FILE"
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SUSPEND_FILE` | `/shared/lsf/site/suspended_users` | Lines of 'user YYYY-MM-DD\|- reason text'. '-' means no expiry. |
| `CONTACT` | `the administrators` | Who to contact, shown in the message. |

## Install

```
cp block-suspended-users.sh $LSF_SERVERDIR/esub.suspend
chmod 755 $LSF_SERVERDIR/esub.suspend
# per job:        bsub -a suspend ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="suspend"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- For a suspension the user cannot bypass, also restrict the user on the server side, in the queue and user configuration.
- Pending and running jobs are not touched.

{% endraw %}
