---
layout: script
title: "Restrict LSF job mail to approved domains"
seo_title: "Restrict LSF job mail to approved domains"
description: "LSF esub that rejects bsub -u addresses outside an allowed list of mail domains, so job notifications cannot be aimed at arbitrary mailboxes."
summary: "bsub -u accepts any address, which turns a large job array with notifications into a way to flood an outside mailbox through your relay. This esub limits recipients to your own domains."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "LSF esub"
code_language: bash
filename: "restrict-mail-recipients.sh"
download: /assets/lsf-scripts/restrict-mail-recipients.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf bsub -u restrict", "lsf job mail domain", "lsf mail spam job array", "lsf esub LSB_SUB_MAIL_USER"]
related:
  - { slug: block-mail-on-large-arrays, title: "Refuse per-job mail on large LSF job arrays" }
  - { slug: default-output-file, title: "Give LSF jobs an output file instead of mailing output" }
  - { slug: sanitize-job-name, title: "Enforce a naming pattern for LSF jobs" }
  - { slug: clear-preload-variables, title: "Stop LD_PRELOAD leaking from login sessions into LSF jobs" }
  - { slug: validate-container-image, title: "Restrict LSF container jobs to approved image locations" }
---
{% raw %}
## What it does

- Reads the address list from LSB_SUB_MAIL_USER.
- Accepts bare user names when ALLOW_LOCAL is 1.
- Rejects any address whose domain is not in ALLOWED_DOMAINS or a subdomain of one.

## The script

[Download restrict-mail-recipients.sh](/assets/lsf-scripts/restrict-mail-recipients.sh){: .download-link} 55 lines, Bash.

```bash
#!/bin/bash
# restrict-mail-recipients.sh - Restrict LSF job mail to approved domains
#
# bsub -u accepts any address, which turns a large job array with
# notifications into a way to flood an outside mailbox through your relay.
# This esub limits recipients to your own domains.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated mail domains jobs may send to.
ALLOWED_DOMAINS="example.org"
# Accept addresses without a domain.
ALLOW_LOCAL=1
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

addrs=$(parm LSB_SUB_MAIL_USER)
[ -z "$addrs" ] && exit 0
for addr in $(printf '%s' "$addrs" | tr ',' ' '); do
    case "$addr" in
        *@*) domain=$(printf '%s' "${addr##*@}" | tr 'A-Z' 'a-z') ;;
        *)  [ "$ALLOW_LOCAL" = 1 ] && continue
            reject "Mail address '$addr' has no domain." ;;
    esac
    ok=0
    for allowed in $ALLOWED_DOMAINS; do
        case "$domain" in "$allowed"|*."$allowed") ok=1 ;; esac
    done
    if [ "$ok" = 0 ]; then
        reject "Job mail to '$addr' is not allowed; use an address at: $ALLOWED_DOMAINS"
    fi
done
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ALLOWED_DOMAINS` | `example.org` | Space-separated mail domains jobs may send to. |
| `ALLOW_LOCAL` | `1` | Accept addresses without a domain. |

## Install

```
cp restrict-mail-recipients.sh $LSF_SERVERDIR/esub.maildom
chmod 755 $LSF_SERVERDIR/esub.maildom
# per job:        bsub -a maildom ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="maildom"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 5 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
