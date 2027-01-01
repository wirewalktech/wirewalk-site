---
layout: script
title: "Stop LD_PRELOAD leaking from login sessions into LSF jobs"
seo_title: "Stop LD_PRELOAD leaking from login sessions into LSF jobs"
description: "LSF esub that blanks LD_PRELOAD and similar loader variables in the job's submission environment, or rejects the job, when a login session sets them."
summary: "bsub copies the whole login environment into the job. Remote desktop and profiling wrappers set LD_PRELOAD to libraries that do not exist on the execution hosts, and every command in the job then prints loader errors or crashes."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: hygiene
category_title: "Naming, paths and mail hygiene"
kind_label: "LSF esub"
code_language: bash
filename: "clear-preload-variables.sh"
download: /assets/lsf-scripts/clear-preload-variables.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf LD_PRELOAD job error", "lsf environment copied into job", "lsf LSB_SUB_MODIFY_ENVFILE", "lsf esub clear variable"]
related:
  - { slug: set-thread-count-from-slots, title: "Set OMP_NUM_THREADS from the LSF slot count" }
  - { slug: restrict-output-paths, title: "Reject LSF jobs whose output cannot be delivered" }
  - { slug: module-environment-starter, title: "LSF job starter that gives jobs a clean module environment" }
  - { slug: sanitize-job-name, title: "Enforce a naming pattern for LSF jobs" }
  - { slug: restrict-submit-hosts, title: "Allow LSF job submission only from login hosts" }
---
{% raw %}
## What it does

- Checks the submission environment for each variable in BLOCKED_VARS.
- In the default mode, writes an empty value for each one found to LSB_SUB_MODIFY_ENVFILE and tells the user.
- With REJECT set to 1, rejects the job instead and names the variables.

## The script

[Download clear-preload-variables.sh](/assets/lsf-scripts/clear-preload-variables.sh){: .download-link} 49 lines, Bash.

```bash
#!/bin/bash
# clear-preload-variables.sh - Stop LD_PRELOAD leaking from login sessions into LSF jobs
#
# bsub copies the whole login environment into the job. Remote desktop and
# profiling wrappers set LD_PRELOAD to libraries that do not exist on the
# execution hosts, and every command in the job then prints loader errors or
# crashes.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated variables that must not reach jobs.
BLOCKED_VARS="LD_PRELOAD LD_AUDIT BASH_ENV"
# Set to 1 to reject instead of blanking.
REJECT=0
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

found=""
for var in $BLOCKED_VARS; do
    eval "value=\${$var:-}"
    # shellcheck disable=SC2154
    [ -n "$value" ] && found="$found $var"
done
[ -z "$found" ] && exit 0
if [ "$REJECT" = 1 ]; then
    reject "Your environment sets$found, which breaks programs on the execution" \
        "hosts. Unset it before bsub."
fi
for var in $found; do
    echo "$var=" >> "$LSB_SUB_MODIFY_ENVFILE"
done
echo "Note:$found cleared for this job (set in your login session)." >&2
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `BLOCKED_VARS` | `LD_PRELOAD LD_AUDIT BASH_ENV` | Space-separated variables that must not reach jobs. |
| `REJECT` | `0` | Set to 1 to reject instead of blanking. |

## Install

```
cp clear-preload-variables.sh $LSF_SERVERDIR/esub.nopreload
chmod 755 $LSF_SERVERDIR/esub.nopreload
# per job:        bsub -a nopreload ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="nopreload"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run against fabricated LSB_SUB_PARM_FILE files, checking the exit code and the contents of LSB_SUB_MODIFY_FILE.

## Things to know

- The documentation says an esub changes environment variables through this file but does not say whether an empty value unsets the variable or sets it to an empty string; both stop the preload, but test what your version does.
- This is a support aid, not a security control: the job runs as the user either way.

{% endraw %}
