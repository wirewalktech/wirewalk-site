---
layout: script
title: "Allow LSF job submission only from login hosts"
seo_title: "Allow LSF job submission only from login hosts"
description: "LSF esub that rejects bsub run on hosts whose name does not match an allowed pattern, which stops jobs from submitting more jobs on compute hosts."
summary: "Jobs that call bsub from inside a job can multiply without anyone noticing until the queue is full. This esub accepts submissions only from hosts whose names you list as patterns."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "restrict-submit-hosts.sh"
download: /assets/lsf-scripts/restrict-submit-hosts.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf restrict submission host", "lsf bsub from compute node", "lsf recursive job submission", "lsf esub hostname check"]
related:
  - { slug: block-root-submissions, title: "Block root and system accounts from submitting LSF jobs" }
  - { slug: throttle-submission-rate, title: "Throttle LSF job submissions per user per minute" }
  - { slug: log-submissions-as-json, title: "Log every LSF submission, accepted or failed, to syslog" }
  - { slug: restrict-host-selection, title: "Stop LSF users pinning jobs to specific hosts" }
  - { slug: lock-project-on-bmod, title: "Lock the LSF project and user group after submission" }
---
{% raw %}
## What it does

- Takes the short name of the host bsub is running on.
- Compares it with each extended regular expression in ALLOWED_HOSTS.
- Rejects when none matches, unless the user is exempt.

## The script

[Download restrict-submit-hosts.sh](/assets/lsf-scripts/restrict-submit-hosts.sh){: .download-link} 49 lines, Bash.

```bash
#!/bin/bash
# restrict-submit-hosts.sh - Allow LSF job submission only from login hosts
#
# Jobs that call bsub from inside a job can multiply without anyone noticing
# until the queue is full. This esub accepts submissions only from hosts whose
# names you list as patterns.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated extended regular expressions matched against the short host
# name.
ALLOWED_HOSTS="^login[0-9]+$ ^lsfmgmt"
# Space-separated users who may submit from anywhere.
EXEMPT_USERS="lsfadmin"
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

in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
host=$(hostname -s 2>/dev/null || hostname)
for pattern in $ALLOWED_HOSTS; do
    if printf '%s' "$host" | grep -Eq "$pattern"; then
        exit 0
    fi
done
reject "Job submission from host '$host' is not allowed. Submit from a login host."
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ALLOWED_HOSTS` | `^login[0-9]+$ ^lsfmgmt` | Space-separated extended regular expressions matched against the short host name. |
| `EXEMPT_USERS` | `lsfadmin` | Space-separated users who may submit from anywhere. |

## Install

```
cp restrict-submit-hosts.sh $LSF_SERVERDIR/esub.subhost
chmod 755 $LSF_SERVERDIR/esub.subhost
# per job:        bsub -a subhost ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="subhost"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The check runs in the user's own process on the submission host, so it stops accidents, not a determined user. For enforcement, remove LSF client access from compute hosts or use the queue HOSTS and submission host controls.

{% endraw %}
