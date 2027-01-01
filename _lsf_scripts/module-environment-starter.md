---
layout: script
title: "LSF job starter that gives jobs a clean module environment"
seo_title: "LSF job starter that gives jobs a clean module environment"
description: "LSF queue-level job starter that initializes environment modules, purges modules inherited from the login session and loads site defaults before the job."
summary: "LSF copies the submission environment into the job, including whatever modules the user had loaded at the time. Jobs then depend on the state of a login shell nobody remembers. This starter gives every job the same known starting point."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: job-starters
category_title: "Job starters"
kind_label: "LSF job starter"
code_language: bash
filename: "module-environment-starter.sh"
download: /assets/lsf-scripts/module-environment-starter.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf job starter example", "lsf JOB_STARTER modules", "lsf clean environment for jobs", "lsf module purge job"]
related:
  - { slug: limit-core-and-umask-starter, title: "LSF job starter that sets umask and resource limits" }
  - { slug: low-priority-nice-starter, title: "LSF job starter that runs scavenger jobs at low priority" }
  - { slug: clear-preload-variables, title: "Stop LD_PRELOAD leaking from login sessions into LSF jobs" }
  - { slug: clean-user-files-in-tmp, title: "Clean a user's /tmp and /dev/shm files after LSF jobs" }
---
{% raw %}
## What it does

- Sources the modules initialization script if it exists.
- Purges inherited modules and loads the modules in DEFAULT_MODULES.
- Replaces itself with the user's command, so exit status and signals pass through unchanged.

## The script

[Download module-environment-starter.sh](/assets/lsf-scripts/module-environment-starter.sh){: .download-link} 37 lines, Bash.

```bash
#!/bin/bash
# module-environment-starter.sh - LSF job starter that gives jobs a clean module environment
#
# LSF copies the submission environment into the job, including whatever
# modules the user had loaded at the time. Jobs then depend on the state of a
# login shell nobody remembers. This starter gives every job the same known
# starting point.
#
# Kind: LSF job starter
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Script that defines the module command.
MODULES_INIT="/etc/profile.d/modules.sh"
# Space-separated modules to load for every job.
DEFAULT_MODULES=""
# Set to 0 to keep modules inherited from the submission environment.
PURGE=1
# ------------------------------------------------------------ END CONFIG

if [ -r "$MODULES_INIT" ]; then
    # shellcheck disable=SC1090
    . "$MODULES_INIT"
    if command -v module > /dev/null 2>&1; then
        [ "$PURGE" = 1 ] && module purge > /dev/null 2>&1
        for m in $DEFAULT_MODULES; do
            module load "$m" > /dev/null 2>&1 || echo "job starter: cannot load module $m" >&2
        done
    fi
fi
# LSF passes the user's command either as separate words or, when the starter
# is configured with "%USRCMD", as one string.
if [ $# -eq 1 ]; then
    exec /bin/sh -c "$1"
fi
exec "$@"
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MODULES_INIT` | `/etc/profile.d/modules.sh` | Script that defines the module command. |
| `DEFAULT_MODULES` | `` | Space-separated modules to load for every job. |
| `PURGE` | `1` | Set to 0 to keep modules inherited from the submission environment. |

## Install

```
cp module-environment-starter.sh /shared/lsf/scripts/ && chmod 755 /shared/lsf/scripts/module-environment-starter.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
JOB_STARTER = /shared/lsf/scripts/module-environment-starter.sh "%USRCMD"
badmin reconfig
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- Jobs that rely on modules loaded before bsub will break when PURGE is on; announce the change and have users load modules in the job script.
- With "%USRCMD" in the starter line the whole command arrives as one string and is run by /bin/sh.

{% endraw %}
