---
layout: script
title: "Stop LSF users pinning jobs to specific hosts"
seo_title: "Stop LSF users pinning jobs to specific hosts"
description: "LSF esub that rejects bsub -m requests naming individual hosts and accepts only approved host groups, so users cannot cherry-pick machines."
summary: "Users who learn which hosts are fastest start pinning every job to them with -m, which unbalances the cluster and breaks when those hosts are down. This esub limits -m to host groups you publish."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "LSF esub"
code_language: bash
filename: "restrict-host-selection.sh"
download: /assets/lsf-scripts/restrict-host-selection.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf bsub -m restrict", "lsf users pick hosts", "lsf host group only", "lsf esub LSB_SUB_HOSTS"]
related:
  - { slug: block-exclusive-jobs, title: "Block bsub -x exclusive jobs outside chosen LSF queues" }
  - { slug: cap-slots-per-job, title: "Cap the slots a single LSF job can request" }
  - { slug: route-gpu-jobs-to-gpu-queue, title: "Route LSF jobs that request GPUs to the GPU queue" }
  - { slug: block-bmod-run-limit-increase, title: "Stop LSF users changing run limits with bmod" }
  - { slug: cap-user-priority, title: "Cap the priority users can give their own LSF jobs" }
---
{% raw %}
## What it does

- Reads LSB_SUB_HOSTS, the list given to bsub -m.
- Strips preference markers such as + and ! from each entry.
- Rejects the job if any entry is not in ALLOWED_GROUPS; exempt users and queues pass.

## The script

[Download restrict-host-selection.sh](/assets/lsf-scripts/restrict-host-selection.sh){: .download-link} 59 lines, Bash.

```bash
#!/bin/bash
# restrict-host-selection.sh - Stop LSF users pinning jobs to specific hosts
#
# Users who learn which hosts are fastest start pinning every job to them with
# -m, which unbalances the cluster and breaks when those hosts are down. This
# esub limits -m to host groups you publish.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated host group names users may pass to -m.
ALLOWED_GROUPS="cpu_hosts gpu_hosts himem_hosts"
# Space-separated users who may name any host.
EXEMPT_USERS="lsfadmin"
# Space-separated queues where -m is unrestricted.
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
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

USER_NAME=$(id -un)

hosts=$(parm LSB_SUB_HOSTS)
[ -z "$hosts" ] && exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
for entry in $hosts; do
    name=${entry%%[+!]*}
    if ! in_list "$ALLOWED_GROUPS" "$name"; then
        reject "bsub -m '$name' is not allowed. Use a host group: $ALLOWED_GROUPS"
    fi
done
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ALLOWED_GROUPS` | `cpu_hosts gpu_hosts himem_hosts` | Space-separated host group names users may pass to -m. |
| `EXEMPT_USERS` | `lsfadmin` | Space-separated users who may name any host. |
| `EXEMPT_QUEUES` | `admin` | Space-separated queues where -m is unrestricted. |

## Install

```
cp restrict-host-selection.sh $LSF_SERVERDIR/esub.nohosts
chmod 755 $LSF_SERVERDIR/esub.nohosts
# per job:        bsub -a nohosts ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="nohosts"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
