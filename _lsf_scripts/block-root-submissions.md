---
layout: script
title: "Block root and system accounts from submitting LSF jobs"
seo_title: "Block root and system accounts from submitting LSF jobs"
description: "LSF esub that rejects bsub from root, from UIDs below a threshold and from a deny list, keeping system identities out of the batch system."
summary: "Jobs submitted as root or a service account run with that identity on the execution hosts and leave files ordinary cleanup cannot touch. This esub refuses them unless the account is explicitly allowed."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "block-root-submissions.sh"
download: /assets/lsf-scripts/block-root-submissions.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf block root jobs", "lsf system account bsub", "lsf deny user submit", "lsf root job submission"]
related:
  - { slug: restrict-submit-hosts, title: "Allow LSF job submission only from login hosts" }
  - { slug: block-suspended-users, title: "Block LSF submissions from suspended users" }
  - { slug: require-project, title: "Require a project on every LSF job" }
  - { slug: restrict-host-selection, title: "Stop LSF users pinning jobs to specific hosts" }
---
{% raw %}
## What it does

- Reads the submitting user's name and numeric UID.
- Accepts users on the allow list.
- Rejects users on the deny list and any UID below MIN_UID.

## The script

[Download block-root-submissions.sh](/assets/lsf-scripts/block-root-submissions.sh){: .download-link} 51 lines, Bash.

```bash
#!/bin/bash
# block-root-submissions.sh - Block root and system accounts from submitting LSF jobs
#
# Jobs submitted as root or a service account run with that identity on the
# execution hosts and leave files ordinary cleanup cannot touch. This esub
# refuses them unless the account is explicitly allowed.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Lowest UID allowed to submit.
MIN_UID=1000
# Space-separated accounts that may never submit.
DENY_USERS="root nobody"
# Space-separated accounts allowed despite a low UID.
ALLOW_USERS="lsfadmin"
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
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

USER_NAME=$(id -un)

uid=$(id -u)
in_list "$ALLOW_USERS" "$USER_NAME" && exit 0
if in_list "$DENY_USERS" "$USER_NAME"; then
    reject "User '$USER_NAME' is not allowed to submit jobs."
fi
if [ "$uid" -lt "$MIN_UID" ]; then
    reject "Account '$USER_NAME' (uid $uid) is a system account and cannot submit jobs."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MIN_UID` | `1000` | Lowest UID allowed to submit. |
| `DENY_USERS` | `root nobody` | Space-separated accounts that may never submit. |
| `ALLOW_USERS` | `lsfadmin` | Space-separated accounts allowed despite a low UID. |

## Install

```
cp block-root-submissions.sh $LSF_SERVERDIR/esub.noroot
chmod 755 $LSF_SERVERDIR/esub.noroot
# per job:        bsub -a noroot ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="noroot"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- LSF itself normally refuses jobs from root unless configured otherwise; this esub mainly covers other low-UID accounts.

{% endraw %}
