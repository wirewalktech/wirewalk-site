---
layout: script
title: "Write a JSON record when each LSF job ends"
seo_title: "Write a JSON record when each LSF job ends"
description: "LSF post-exec script that appends one JSON line per finished job with job ID, user, queue, hosts and exit status to syslog for dashboards and audits."
summary: "lsb.acct holds everything about finished jobs in a positional format that needs a dedicated parser. A JSON line written as each job ends gives log platforms the basics with no parser at all."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: audit-notify
category_title: "Audit logging and notifications"
kind_label: "LSF post-exec"
code_language: bash
filename: "write-job-end-record.sh"
download: /assets/lsf-scripts/write-job-end-record.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf job end json", "lsf POST_EXEC logging", "lsf LSB_JOBEXIT_STAT", "lsf job accounting to syslog"]
related:
  - { slug: log-submissions-as-json, title: "Log every LSF submission, accepted or failed, to syslog" }
  - { slug: mail-admin-on-job-failure, title: "Mail LSF admins when jobs end with chosen exit codes" }
  - { slug: save-job-script-copy, title: "Keep a copy of every LSF job script" }
  - { slug: print-submission-summary, title: "Tell LSF users where their job actually went" }
  - { slug: record-job-energy, title: "Record CPU energy per LSF job with RAPL counters" }
---
{% raw %}
## What it does

- Collects job ID, array index, user, queue, project, slot count and host list from the post-exec environment.
- Adds the exit status LSF provides and whether the job is being requeued.
- Sends the record to syslog through logger.

## The script

[Download write-job-end-record.sh](/assets/lsf-scripts/write-job-end-record.sh){: .download-link} 33 lines, Bash.

```bash
#!/bin/bash
# write-job-end-record.sh - Write a JSON record when each LSF job ends
#
# lsb.acct holds everything about finished jobs in a positional format that
# needs a dedicated parser. A JSON line written as each job ends gives log
# platforms the basics with no parser at all.
#
# Kind: LSF post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# syslog tag.
TAG="lsf-job-end"
# syslog facility.priority.
FACILITY="local3.info"
# logger command.
LOGGER="logger"
# ------------------------------------------------------------ END CONFIG

# Escape a string for use inside a JSON string literal.
json_escape() {
    printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' | tr -d '\n\r\t'
}

record=$(printf '{"job_id":%s,"index":%s,"user":"%s","queue":"%s","project":"%s","slots":%s,"hosts":"%s","exit_stat":%s,"requeued":%s,"host":"%s"}' \
    "${LSB_JOBID:-0}" "${LSB_JOBINDEX:-0}" "$(json_escape "$(id -un)")" \
    "$(json_escape "${LSB_QUEUE:-}")" "$(json_escape "${LSB_PROJECT_NAME:-}")" \
    "${LSB_DJOB_NUMPROC:-1}" "$(json_escape "${LSB_MCPU_HOSTS:-}")" \
    "${LSB_JOBEXIT_STAT:-0}" "$([ -n "${LSB_JOBPEND:-}" ] && echo true || echo false)" \
    "$(json_escape "$(hostname)")")
"$LOGGER" -t "$TAG" -p "$FACILITY" -- "$record" 2>/dev/null
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `TAG` | `lsf-job-end` | syslog tag. |
| `FACILITY` | `local3.info` | syslog facility.priority. |
| `LOGGER` | `logger` | logger command. |

## Install

```
cp write-job-end-record.sh /shared/lsf/scripts/write-job-end-record.sh && chmod 755 /shared/lsf/scripts/write-job-end-record.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
POST_EXEC = /shared/lsf/scripts/write-job-end-record.sh
badmin reconfig
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- LSB_JOBEXIT_STAT is recorded as LSF provides it. On many versions that is the raw wait status, where a normal exit code is the value divided by 256; confirm on yours before charting it.
- Resource usage is not available to a post-exec; take CPU time and memory from lsb.acct or bacct.

{% endraw %}
