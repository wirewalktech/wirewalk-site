---
layout: script
title: "Disable core dumps for LSF jobs by default"
seo_title: "Disable core dumps for LSF jobs by default"
description: "LSF esub that sets the core file size limit to zero when bsub was called without -C, so crashing parallel jobs do not fill shared filesystems."
summary: "A crashing MPI job can write one multi-gigabyte core file per rank into a shared directory. This esub turns core dumps off unless the user asks for them with -C."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "LSF esub"
code_language: bash
filename: "default-core-limit-zero.sh"
download: /assets/lsf-scripts/default-core-limit-zero.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf disable core dumps", "bsub -C 0 default", "lsf core files fill disk", "lsf CORELIMIT esub"]
related:
  - { slug: default-output-file, title: "Give LSF jobs an output file instead of mailing output" }
  - { slug: default-run-limit-by-queue, title: "Set a default LSF run limit per queue" }
  - { slug: limit-core-and-umask-starter, title: "LSF job starter that sets umask and resource limits" }
  - { slug: set-app-profile-from-command, title: "Pick the LSF application profile from the command name" }
---
{% raw %}
## What it does

- Checks whether the job sets LSB_SUB_RLIMIT_CORE.
- If not, writes a core limit of 0 to the modify file.
- Leaves jobs in DEBUG_QUEUES alone, so developers can still collect cores there.

## The script

[Download default-core-limit-zero.sh](/assets/lsf-scripts/default-core-limit-zero.sh){: .download-link} 47 lines, Bash.

```bash
#!/bin/bash
# default-core-limit-zero.sh - Disable core dumps for LSF jobs by default
#
# A crashing MPI job can write one multi-gigabyte core file per rank into a
# shared directory. This esub turns core dumps off unless the user asks for
# them with -C.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues where the system default core limit stays in effect.
DEBUG_QUEUES="debug"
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
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

is_bmod && exit 0
[ -n "$(parm LSB_SUB_RLIMIT_CORE)" ] && exit 0
in_list "$DEBUG_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
modify LSB_SUB_RLIMIT_CORE 0
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `DEBUG_QUEUES` | `debug` | Space-separated queues where the system default core limit stays in effect. |

## Install

```
cp default-core-limit-zero.sh $LSF_SERVERDIR/esub.nocore
chmod 755 $LSF_SERVERDIR/esub.nocore
# per job:        bsub -a nocore ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="nocore"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- CORELIMIT in lsb.queues sets the same limit for a whole queue; the esub is for a cluster-wide default with per-job opt-out.

{% endraw %}
