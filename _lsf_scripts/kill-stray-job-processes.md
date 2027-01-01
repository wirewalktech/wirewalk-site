---
layout: script
title: "Kill processes an LSF job left behind on its hosts"
seo_title: "Kill processes an LSF job left behind on its hosts"
description: "LSF host-based post-exec script that finds processes still carrying the ended job's LSB_JOBID in their environment and kills them on every execution host."
summary: "Daemonized helpers and detached MPI ranks can outlive the job that started them and take CPU and memory from the next job on the host. This post-exec removes what still belongs to the job that just ended."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: node-setup-cleanup
category_title: "Pre-exec and post-exec"
kind_label: "LSF host post-exec"
code_language: bash
filename: "kill-stray-job-processes.sh"
download: /assets/lsf-scripts/kill-stray-job-processes.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf kill leftover processes", "lsf HOST_POST_EXEC cleanup", "lsf orphan processes after job", "lsf host dirty after job"]
related:
  - { slug: kill-leftover-gpu-processes, title: "Kill an LSF job's leftover GPU processes" }
  - { slug: clean-user-files-in-tmp, title: "Clean a user's /tmp and /dev/shm files after LSF jobs" }
  - { slug: remove-job-scratch-dir, title: "Remove the per-job scratch directory in an LSF post-exec" }
  - { slug: drop-page-cache-post-exec, title: "Drop the page cache after exclusive LSF jobs" }
  - { slug: restrict-submit-hosts, title: "Allow LSF job submission only from login hosts" }
---
{% raw %}
## What it does

- Scans /proc for processes and reads each one's environment.
- Keeps those whose LSB_JOBID equals the ended job, skipping its own process tree.
- Sends SIGKILL to each, or only lists them when DRY_RUN is 1.

## The script

[Download kill-stray-job-processes.sh](/assets/lsf-scripts/kill-stray-job-processes.sh){: .download-link} 37 lines, Bash.

```bash
#!/bin/bash
# kill-stray-job-processes.sh - Kill processes an LSF job left behind on its hosts
#
# Daemonized helpers and detached MPI ranks can outlive the job that started
# them and take CPU and memory from the next job on the host. This post-exec
# removes what still belongs to the job that just ended.
#
# Kind: LSF host post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Location of procfs.
PROC="/proc"
# Set to 1 to log what would be killed without killing it.
DRY_RUN=0
# Where kills are recorded on each host.
LOG_FILE="/var/log/lsf_stray_kill.log"
# ------------------------------------------------------------ END CONFIG

[ -n "${LSB_JOBID:-}" ] || exit 0
killed=""
for envfile in "$PROC"/[0-9]*/environ; do
    [ -r "$envfile" ] || continue
    pid=${envfile%/environ}
    pid=${pid##*/}
    [ "$pid" = "$$" ] || [ "$pid" = "$PPID" ] && continue
    if tr '\0' '\n' < "$envfile" 2>/dev/null | grep -qx "LSB_JOBID=$LSB_JOBID"; then
        killed="$killed $pid"
        [ "$DRY_RUN" = 1 ] || kill -KILL "$pid" 2>/dev/null
    fi
done
if [ -n "$killed" ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') job $LSB_JOBID on $(hostname): leftover pids$killed (dry_run=$DRY_RUN)" \
        >> "$LOG_FILE" 2>/dev/null
fi
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `PROC` | `/proc` | Location of procfs. |
| `DRY_RUN` | `0` | Set to 1 to log what would be killed without killing it. |
| `LOG_FILE` | `/var/log/lsf_stray_kill.log` | Where kills are recorded on each host. |

## Install

```
cp kill-stray-job-processes.sh /shared/lsf/scripts/kill-stray-job-processes.sh && chmod 755 /shared/lsf/scripts/kill-stray-job-processes.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
HOST_POST_EXEC = /shared/lsf/scripts/kill-stray-job-processes.sh
badmin reconfig
# lsf.sudoers: this script needs root, so pre- and post-exec must run as root
LSB_PRE_POST_EXEC_USER=root
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- Reading other users' /proc/PID/environ needs root, hence the lsf.sudoers setting. Without it the script only sees the job owner's processes, which is usually enough.
- Processes that clear their environment are not found; cgroup-based process tracking in LSF is the dependable mechanism.

{% endraw %}
