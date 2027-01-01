---
layout: script
title: "Give LSF jobs an output file instead of mailing output"
seo_title: "Give LSF jobs an output file instead of mailing output"
description: "LSF esub that sets -o to a job-ID based file name when a batch job has no output file, so LSF does not send the job's output by email."
summary: "A batch job submitted without -o has its whole output mailed to the user when it ends. On a cluster that means megabytes of mail per job array and a mail server that falls over."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: defaults-autofill
category_title: "Defaults and auto-fill"
kind_label: "LSF esub"
code_language: bash
filename: "default-output-file.sh"
download: /assets/lsf-scripts/default-output-file.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf job output sent by email", "bsub -o default", "lsf stop job output mail", "lsf esub LSB_SUB_OUT_FILE"]
related:
  - { slug: restrict-output-paths, title: "Reject LSF jobs whose output cannot be delivered" }
  - { slug: block-mail-on-large-arrays, title: "Refuse per-job mail on large LSF job arrays" }
  - { slug: default-run-limit-by-queue, title: "Set a default LSF run limit per queue" }
  - { slug: default-project-from-group, title: "Set the LSF project from the user's Unix group" }
  - { slug: validate-project-membership, title: "Check LSF projects against a membership file" }
---
{% raw %}
## What it does

- Skips interactive jobs, bmod requests and jobs that already set -o.
- Sets LSB_SUB_OUT_FILE to the configured pattern, which LSF expands with the job ID and array index.
- Leaves -e alone, so stderr joins stdout unless the user separated them.

## The script

[Download default-output-file.sh](/assets/lsf-scripts/default-output-file.sh){: .download-link} 46 lines, Bash.

```bash
#!/bin/bash
# default-output-file.sh - Give LSF jobs an output file instead of mailing output
#
# A batch job submitted without -o has its whole output mailed to the user
# when it ends. On a cluster that means megabytes of mail per job array and a
# mail server that falls over.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Output file name; %J is the job ID and %I the array index.
OUT_PATTERN="lsf-%J.out"
# Pattern used for job arrays.
ARRAY_PATTERN="lsf-%J-%I.out"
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

is_bmod && exit 0
[ "$(parm LSB_SUB_INTERACTIVE)" = "Y" ] && exit 0
[ -n "$(parm LSB_SUB_OUT_FILE)" ] && exit 0
case "$(parm LSB_SUB_JOB_NAME)" in
    *\[*\]*) modify LSB_SUB_OUT_FILE "$ARRAY_PATTERN" ;;
    *)        modify LSB_SUB_OUT_FILE "$OUT_PATTERN" ;;
esac
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `OUT_PATTERN` | `lsf-%J.out` | Output file name; %J is the job ID and %I the array index. |
| `ARRAY_PATTERN` | `lsf-%J-%I.out` | Pattern used for job arrays. |

## Install

```
cp default-output-file.sh $LSF_SERVERDIR/esub.defout
chmod 755 $LSF_SERVERDIR/esub.defout
# per job:        bsub -a defout ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="defout"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The file is created relative to the job's working directory. If users submit from directories the execution hosts cannot write to, combine this with the output path check.

{% endraw %}
