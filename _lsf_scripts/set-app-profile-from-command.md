---
layout: script
title: "Pick the LSF application profile from the command name"
seo_title: "Pick the LSF application profile from the command name"
description: "LSF esub that sets -app to a matching application profile when the job command starts with a known program name and the user did not choose a profile."
summary: "Application profiles carry the right run limits, pre-exec steps and resource requirements for a code, but only if users remember -app. This esub selects the profile from the first word of the command."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "LSF esub"
code_language: bash
filename: "set-app-profile-from-command.sh"
download: /assets/lsf-scripts/set-app-profile-from-command.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf application profile automatic", "bsub -app default", "lsf esub LSB_SUB3_APP", "lsf lsb.applications select by command"]
related:
  - { slug: require-license-rusage, title: "Add missing license reservations to LSF jobs" }
  - { slug: default-job-group, title: "Put every LSF job in a per-user job group" }
  - { slug: route-by-slot-count, title: "Route LSF jobs by slot count" }
  - { slug: set-thread-count-from-slots, title: "Set OMP_NUM_THREADS from the LSF slot count" }
  - { slug: run-esub-locally, title: "Test an LSF esub from the command line without bsub" }
---
{% raw %}
## What it does

- Skips jobs that already name an application profile.
- Takes the base name of the first word of LSB_SUB_COMMAND_LINE.
- Sets LSB_SUB3_APP when that name is in the COMMAND_PROFILES table.

## The script

[Download set-app-profile-from-command.sh](/assets/lsf-scripts/set-app-profile-from-command.sh){: .download-link} 52 lines, Bash.

```bash
#!/bin/bash
# set-app-profile-from-command.sh - Pick the LSF application profile from the command name
#
# Application profiles carry the right run limits, pre-exec steps and resource
# requirements for a code, but only if users remember -app. This esub selects
# the profile from the first word of the command.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated command:profile pairs. The command is matched on its base
# name.
COMMAND_PROFILES="fluent:fluent_app abaqus:abaqus_app vasp_std:vasp_app"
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
# Look up KEY in a "key:value key:value" table, else print the default.
lookup() {
    for kv in $1; do
        if [ "${kv%%:*}" = "$2" ]; then echo "${kv#*:}"; return; fi
    done
    echo "$3"
}

is_bmod && exit 0
[ -n "$(parm LSB_SUB3_APP)" ] && exit 0
cmd=$(parm LSB_SUB_COMMAND_LINE)
first=${cmd%% *}
first=${first##*/}
profile=$(lookup "$COMMAND_PROFILES" "$first" "")
[ -n "$profile" ] && modify LSB_SUB3_APP "$profile"
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `COMMAND_PROFILES` | `fluent:fluent_app abaqus:abaqus_app vasp_std:vasp_app` | Space-separated command:profile pairs. The command is matched on its base name. |

## Install

```
cp set-app-profile-from-command.sh $LSF_SERVERDIR/esub.autoapp
chmod 755 $LSF_SERVERDIR/esub.autoapp
# per job:        bsub -a autoapp ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="autoapp"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- Jobs submitted as a script (bsub < job.sh) show the script, not the program it runs, so only direct command submissions are matched.
- The profile must exist in lsb.applications or bsub rejects the job.

{% endraw %}
