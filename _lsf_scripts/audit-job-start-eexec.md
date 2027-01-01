---
layout: script
title: "Log LSF job starts on the execution host with eexec"
seo_title: "Log LSF job starts on the execution host with eexec"
description: "LSF eexec that writes a syslog line on each execution host when a job starts there, with job ID, user, queue and process ID, for host-side audit trails."
summary: "Security teams ask which user ran what on a host at a given time, and want the answer from the host's own logs rather than from the scheduler. An eexec runs on the execution host for every job and can write that record locally."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: audit-notify
category_title: "Audit logging and notifications"
kind_label: "LSF eexec"
code_language: bash
filename: "audit-job-start-eexec.sh"
download: /assets/lsf-scripts/audit-job-start-eexec.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf eexec example", "lsf audit job start host", "lsf LS_EXEC_T", "lsf who ran job on host syslog"]
related:
  - { slug: log-submissions-as-json, title: "Log every LSF submission, accepted or failed, to syslog" }
  - { slug: write-job-end-record, title: "Write a JSON record when each LSF job ends" }
  - { slug: save-job-script-copy, title: "Keep a copy of every LSF job script" }
  - { slug: mail-admin-on-job-failure, title: "Mail LSF admins when jobs end with chosen exit codes" }
  - { slug: cap-memory-limit, title: "Reject LSF memory limits larger than any host" }
---
{% raw %}
## What it does

- Reads the execution stage from LS_EXEC_T and acts only on START.
- Collects the job ID, array index, user, queue and the process ID LSF passes in LS_JOBPID.
- Writes one line to syslog through logger and always exits 0 so the job is not affected.

## The script

[Download audit-job-start-eexec.sh](/assets/lsf-scripts/audit-job-start-eexec.sh){: .download-link} 28 lines, Bash.

```bash
#!/bin/bash
# audit-job-start-eexec.sh - Log LSF job starts on the execution host with eexec
#
# Security teams ask which user ran what on a host at a given time, and want
# the answer from the host's own logs rather than from the scheduler. An eexec
# runs on the execution host for every job and can write that record locally.
#
# Kind: LSF eexec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# syslog tag.
TAG="lsf-exec"
# syslog facility.priority.
FACILITY="authpriv.info"
# logger command (a full path if it is not on PATH).
LOGGER="logger"
# ------------------------------------------------------------ END CONFIG

# Data written by an esub arrives on standard input; this eexec does not use
# it, but it must be drained.
cat > /dev/null
[ "${LS_EXEC_T:-}" = "START" ] || exit 0
"$LOGGER" -t "$TAG" -p "$FACILITY" -- \
    "job=${LSB_JOBID:-none} index=${LSB_JOBINDEX:-0} user=$(id -un)" \
    "queue=${LSB_QUEUE:-none} pid=${LS_JOBPID:-0} name=${LSB_JOBNAME:-}" 2>/dev/null
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `TAG` | `lsf-exec` | syslog tag. |
| `FACILITY` | `authpriv.info` | syslog facility.priority. |
| `LOGGER` | `logger` | logger command (a full path if it is not on PATH). |

## Install

```
# LSF runs a single eexec for every job; merge with any existing one
cp audit-job-start-eexec.sh $LSF_SERVERDIR/eexec
chmod 755 $LSF_SERVERDIR/eexec
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- There can be only one eexec per cluster and it runs for every job and remote task, so keep it fast. Merge this logic into an existing eexec if you have one.
- The documentation read for this collection does not state which account runs eexec; check on your version before relying on it for anything privileged.

{% endraw %}
