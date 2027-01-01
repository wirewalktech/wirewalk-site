---
layout: script
title: "Refuse per-job mail on large LSF job arrays"
seo_title: "Refuse per-job mail on large LSF job arrays"
description: "LSF esub that rejects bsub -B and -N notifications on job arrays above a size, so a 10,000 element array does not send 20,000 emails."
summary: "With -B or -N every element of a job array sends its own mail. On a large array that floods the mail relay and can get the cluster's sender address blocklisted."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "LSF esub"
code_language: bash
filename: "block-mail-on-large-arrays.sh"
download: /assets/lsf-scripts/block-mail-on-large-arrays.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf job array email flood", "bsub -N array", "lsf too many emails", "lsf esub notify"]
related:
  - { slug: restrict-mail-recipients, title: "Restrict LSF job mail to approved domains" }
  - { slug: default-output-file, title: "Give LSF jobs an output file instead of mailing output" }
  - { slug: cap-array-size, title: "Cap the size of LSF job arrays per queue" }
  - { slug: clear-preload-variables, title: "Stop LD_PRELOAD leaking from login sessions into LSF jobs" }
  - { slug: defer-large-jobs-to-off-hours, title: "Start large LSF jobs only outside business hours" }
---
{% raw %}
## What it does

- Parses the array range from LSB_SUB_JOB_NAME and counts the elements.
- Checks whether begin or end notification was requested.
- Rejects arrays above MAX_ELEMENTS_WITH_MAIL that ask for either.

## The script

[Download block-mail-on-large-arrays.sh](/assets/lsf-scripts/block-mail-on-large-arrays.sh){: .download-link} 58 lines, Bash.

```bash
#!/bin/bash
# block-mail-on-large-arrays.sh - Refuse per-job mail on large LSF job arrays
#
# With -B or -N every element of a job array sends its own mail. On a large
# array that floods the mail relay and can get the cluster's sender address
# blocklisted.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Largest array that may request -B or -N.
MAX_ELEMENTS_WITH_MAIL=20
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

# Print "start end sSTEP" for a job name such as name[1-100:2]%10 (the step
# keeps an "s" prefix so an absent step is still a word). Prints nothing
# when the name has no array index list.
array_spec() {
    printf '%s' "$1" | sed -n 's/^[^[]*\[\([0-9][0-9]*\)-\([0-9][0-9]*\)\(:\([0-9][0-9]*\)\)\{0,1\}[^]]*\]\(%[0-9][0-9]*\)\{0,1\}$/\1 \2 s\4/p'
}

spec=$(array_spec "$(parm LSB_SUB_JOB_NAME)")
[ -z "$spec" ] && exit 0
if [ "$(parm LSB_SUB_NOTIFY_BEGIN)" != "Y" ] && [ "$(parm LSB_SUB_NOTIFY_END)" != "Y" ]; then
    exit 0
fi
# shellcheck disable=SC2086
set -- $spec
step=${3#s}
[ "${step:-0}" -lt 1 ] && step=1
count=$(( ($2 - $1) / step + 1 ))
if [ "$count" -gt "$MAX_ELEMENTS_WITH_MAIL" ]; then
    reject "A $count element array with -B or -N would send at least $count emails." \
        "Remove -B and -N and check results with bjobs."
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_ELEMENTS_WITH_MAIL` | `20` | Largest array that may request -B or -N. |

## Install

```
cp block-mail-on-large-arrays.sh $LSF_SERVERDIR/esub.arraymail
chmod 755 $LSF_SERVERDIR/esub.arraymail
# per job:        bsub -a arraymail ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="arraymail"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- An array with no -o file also mails its output for every element; pair this with the default output file esub.

{% endraw %}
