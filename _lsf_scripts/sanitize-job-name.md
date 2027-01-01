---
layout: script
title: "Enforce a naming pattern for LSF jobs"
seo_title: "Enforce a naming pattern for LSF jobs"
description: "LSF esub that rejects bsub -J names that are too long or use characters outside a safe set, keeping bjobs output and generated file names clean."
summary: "Job names end up in output file names, in dependency expressions and in monitoring dashboards. Names with spaces, quotes or shell metacharacters break scripts that parse them."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "LSF esub"
code_language: bash
filename: "sanitize-job-name.sh"
download: /assets/lsf-scripts/sanitize-job-name.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf job name restrictions", "bsub -J validation", "lsf job name special characters", "lsf job name length"]
related:
  - { slug: restrict-output-paths, title: "Reject LSF jobs whose output cannot be delivered" }
  - { slug: cap-array-size, title: "Cap the size of LSF job arrays per queue" }
  - { slug: restrict-mail-recipients, title: "Restrict LSF job mail to approved domains" }
  - { slug: block-mail-on-large-arrays, title: "Refuse per-job mail on large LSF job arrays" }
---
{% raw %}
## What it does

- Reads LSB_SUB_JOB_NAME and removes any array index list and slot limit.
- Rejects names longer than MAX_LENGTH.
- Rejects names that do not match NAME_PATTERN.

## The script

[Download sanitize-job-name.sh](/assets/lsf-scripts/sanitize-job-name.sh){: .download-link} 49 lines, Bash.

```bash
#!/bin/bash
# sanitize-job-name.sh - Enforce a naming pattern for LSF jobs
#
# Job names end up in output file names, in dependency expressions and in
# monitoring dashboards. Names with spaces, quotes or shell metacharacters
# break scripts that parse them.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Longest job name accepted, not counting the array index list.
MAX_LENGTH=64
# Extended regular expression a job name must match.
NAME_PATTERN="^[A-Za-z0-9][A-Za-z0-9_.+=-]*$"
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

name=$(parm LSB_SUB_JOB_NAME)
[ -z "$name" ] && exit 0
base=${name%%\[*}
if [ "${#base}" -gt "$MAX_LENGTH" ]; then
    reject "Job name is ${#base} characters; the limit is $MAX_LENGTH."
fi
if [ -n "$base" ] && ! printf '%s' "$base" | grep -Eq "$NAME_PATTERN"; then
    reject "Job name '$base' has characters that are not allowed." \
        "Use letters, digits and _ . + = -"
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_LENGTH` | `64` | Longest job name accepted, not counting the array index list. |
| `NAME_PATTERN` | `^[A-Za-z0-9][A-Za-z0-9_.+=-]*$` | Extended regular expression a job name must match. |

## Install

```
cp sanitize-job-name.sh $LSF_SERVERDIR/esub.jobname
chmod 755 $LSF_SERVERDIR/esub.jobname
# per job:        bsub -a jobname ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="jobname"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

{% endraw %}
