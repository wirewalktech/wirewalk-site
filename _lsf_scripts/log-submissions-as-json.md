---
layout: script
title: "Log every LSF submission, accepted or failed, to syslog"
seo_title: "Log every LSF submission, accepted or failed, to syslog"
description: "LSF epsub that writes one JSON record per bsub call to syslog with the job ID, final queue, error number and the main requested options."
summary: "lsb.events records jobs that were accepted, in a format that needs a parser, and nothing about submissions that failed. An epsub runs after every submission attempt and knows the outcome, so it can log both."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: audit-notify
category_title: "Audit logging and notifications"
kind_label: "LSF epsub"
code_language: bash
filename: "log-submissions-as-json.sh"
download: /assets/lsf-scripts/log-submissions-as-json.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf epsub example", "lsf log job submissions", "lsf failed submission log", "lsf LSB_SUB_JOB_ID epsub"]
related:
  - { slug: print-submission-summary, title: "Tell LSF users where their job actually went" }
  - { slug: write-job-end-record, title: "Write a JSON record when each LSF job ends" }
  - { slug: audit-job-start-eexec, title: "Log LSF job starts on the execution host with eexec" }
  - { slug: save-job-script-copy, title: "Keep a copy of every LSF job script" }
  - { slug: restrict-submit-hosts, title: "Allow LSF job submission only from login hosts" }
---
{% raw %}
## What it does

- Reads the job ID, final queue and error number that LSF passes to an epsub.
- Reads project, slots, run limit and job name from the submission parameter file.
- Sends one JSON line to syslog through logger, tagged so it can be filtered.

## The script

[Download log-submissions-as-json.sh](/assets/lsf-scripts/log-submissions-as-json.sh){: .download-link} 42 lines, Bash.

```bash
#!/bin/bash
# log-submissions-as-json.sh - Log every LSF submission, accepted or failed, to syslog
#
# lsb.events records jobs that were accepted, in a format that needs a parser,
# and nothing about submissions that failed. An epsub runs after every
# submission attempt and knows the outcome, so it can log both.
#
# Kind: LSF epsub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# syslog tag.
TAG="lsf-submit"
# syslog facility.priority.
FACILITY="local3.info"
# logger command (a full path if it is not on PATH).
LOGGER="logger"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}

# Escape a string for use inside a JSON string literal.
json_escape() {
    printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' | tr -d '\n\r\t'
}

job_id=${LSB_SUB_JOB_ID:--1}
record=$(printf '{"user":"%s","host":"%s","job_id":%s,"queue":"%s","err":%s,"project":"%s","slots":"%s","run_limit_s":"%s","name":"%s"}' \
    "$(json_escape "$(id -un)")" "$(json_escape "$(hostname)")" \
    "${job_id:--1}" "$(json_escape "${LSB_SUB_JOB_QUEUE:-}")" "${LSB_SUB_JOB_ERR:-0}" \
    "$(json_escape "$(parm LSB_SUB_PROJECT_NAME)")" \
    "$(json_escape "$(parm LSB_SUB_NUM_PROCESSORS)")" \
    "$(json_escape "$(parm LSB_SUB_RLIMIT_RUN)")" \
    "$(json_escape "$(parm LSB_SUB_JOB_NAME)")")
"$LOGGER" -t "$TAG" -p "$FACILITY" -- "$record" 2>/dev/null
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `TAG` | `lsf-submit` | syslog tag. |
| `FACILITY` | `local3.info` | syslog facility.priority. |
| `LOGGER` | `logger` | logger command (a full path if it is not on PATH). |

## Install

```
cp log-submissions-as-json.sh $LSF_SERVERDIR/epsub.sublog
chmod 755 $LSF_SERVERDIR/epsub.sublog
# per job:        bsub -a sublog ...
# for every job:  add to lsf.conf (space-separated list)
LSB_ESUB_METHOD="sublog"
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- An epsub runs as the submitting user on the submission host, so the log is only as trustworthy as that host. It complements lsb.events; it does not replace it.
- Forward the syslog facility from the login hosts to your log server.

{% endraw %}
