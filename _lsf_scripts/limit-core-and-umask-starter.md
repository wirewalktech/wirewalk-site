---
layout: script
title: "LSF job starter that sets umask and resource limits"
seo_title: "LSF job starter that sets umask and resource limits"
description: "LSF queue-level job starter that applies a site umask, disables core dumps and raises the open-file and stack limits before running the user's command."
summary: "Jobs inherit limits and umask from the daemon that starts them, not from the user's login shell, so output files come out with surprising permissions and codes fail on a low stack or file limit. This starter sets them explicitly for every job in the queue."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: job-starters
category_title: "Job starters"
kind_label: "LSF job starter"
code_language: bash
filename: "limit-core-and-umask-starter.sh"
download: /assets/lsf-scripts/limit-core-and-umask-starter.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf job starter ulimit", "lsf umask for jobs", "lsf stack size unlimited jobs", "lsf JOB_STARTER limits"]
related:
  - { slug: module-environment-starter, title: "LSF job starter that gives jobs a clean module environment" }
  - { slug: default-core-limit-zero, title: "Disable core dumps for LSF jobs by default" }
  - { slug: low-priority-nice-starter, title: "LSF job starter that runs scavenger jobs at low priority" }
  - { slug: cap-memory-limit, title: "Reject LSF memory limits larger than any host" }
---
{% raw %}
## What it does

- Sets the umask to UMASK.
- Applies each configured ulimit and reports, without failing, any the host does not allow.
- Replaces itself with the user's command.

## The script

[Download limit-core-and-umask-starter.sh](/assets/lsf-scripts/limit-core-and-umask-starter.sh){: .download-link} 35 lines, Bash.

```bash
#!/bin/bash
# limit-core-and-umask-starter.sh - LSF job starter that sets umask and resource limits
#
# Jobs inherit limits and umask from the daemon that starts them, not from the
# user's login shell, so output files come out with surprising permissions and
# codes fail on a low stack or file limit. This starter sets them explicitly
# for every job in the queue.
#
# Kind: LSF job starter
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# umask for job processes.
UMASK="027"
# ulimit -c value; empty leaves it unchanged.
CORE_LIMIT="0"
# ulimit -n value; empty leaves it unchanged.
NOFILE_LIMIT="65536"
# ulimit -s value; empty leaves it unchanged.
STACK_LIMIT="unlimited"
# ------------------------------------------------------------ END CONFIG

umask "$UMASK"
set_limit() {
    [ -n "$2" ] || return 0
    ulimit "$1" "$2" 2>/dev/null || echo "job starter: cannot set ulimit $1 $2 on $(hostname)" >&2
}
set_limit -c "$CORE_LIMIT"
set_limit -n "$NOFILE_LIMIT"
set_limit -s "$STACK_LIMIT"
if [ $# -eq 1 ]; then
    exec /bin/sh -c "$1"
fi
exec "$@"
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `UMASK` | `027` | umask for job processes. |
| `CORE_LIMIT` | `0` | ulimit -c value; empty leaves it unchanged. |
| `NOFILE_LIMIT` | `65536` | ulimit -n value; empty leaves it unchanged. |
| `STACK_LIMIT` | `unlimited` | ulimit -s value; empty leaves it unchanged. |

## Install

```
cp limit-core-and-umask-starter.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/limit-core-and-umask-starter.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
JOB_STARTER = /shared/lsf/scripts/limit-core-and-umask-starter.sh "%USRCMD"
badmin reconfig
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- Limits given with bsub options (for example -C or -S) are applied by LSF before the starter runs; the starter then overrides them. Leave a knob empty if users should keep control of that limit.
- A starter cannot raise a hard limit above what the daemon's own limits allow.

{% endraw %}
