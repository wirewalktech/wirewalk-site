---
layout: script
title: "Kill an LSF job's leftover GPU processes"
seo_title: "Kill an LSF job's leftover GPU processes"
description: "LSF host-based post-exec script that finds processes still holding GPU memory whose environment carries the ended job's ID and kills them."
summary: "Processes that detach from a job can survive it and keep GPU memory allocated, so the next job on that GPU fails with out-of-memory. This post-exec removes only the GPU processes that belong to the job that just ended."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: gpu-policy
category_title: "GPU policy"
kind_label: "LSF host post-exec"
code_language: bash
filename: "kill-leftover-gpu-processes.sh"
download: /assets/lsf-scripts/kill-leftover-gpu-processes.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf gpu memory not freed", "lsf zombie gpu process", "lsf post-exec kill gpu processes", "cuda out of memory after previous job"]
related:
  - { slug: check-gpus-pre-exec, title: "Check GPU health in an LSF pre-exec" }
  - { slug: kill-stray-job-processes, title: "Kill processes an LSF job left behind on its hosts" }
  - { slug: gpu-health-elim, title: "Report GPU temperature and ECC errors to LSF with an elim" }
  - { slug: require-gpu-request-in-gpu-queue, title: "Keep CPU-only jobs out of the LSF GPU queue" }
---
{% raw %}
## What it does

- Lists the PIDs of compute processes on the GPUs with nvidia-smi.
- Reads each PID's environment and keeps those whose LSB_JOBID equals the ended job.
- Sends SIGKILL to those PIDs, or only reports them when DRY_RUN is 1.

## The script

[Download kill-leftover-gpu-processes.sh](/assets/lsf-scripts/kill-leftover-gpu-processes.sh){: .download-link} 35 lines, Bash.

```bash
#!/bin/bash
# kill-leftover-gpu-processes.sh - Kill an LSF job's leftover GPU processes
#
# Processes that detach from a job can survive it and keep GPU memory
# allocated, so the next job on that GPU fails with out-of-memory. This post-
# exec removes only the GPU processes that belong to the job that just ended.
#
# Kind: LSF host post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# nvidia-smi command.
NVIDIA_SMI="nvidia-smi"
# Location of procfs.
PROC="/proc"
# Set to 1 to report without killing.
DRY_RUN=0
# Where actions are recorded on each host.
LOG_FILE="/var/log/lsf_gpu_cleanup.log"
# ------------------------------------------------------------ END CONFIG

[ -n "${LSB_JOBID:-}" ] || exit 0
pids=$("$NVIDIA_SMI" --query-compute-apps=pid --format=csv,noheader 2>/dev/null) || exit 0
for pid in $pids; do
    case "$pid" in ''|*[!0-9]*) continue ;; esac
    envfile="$PROC/$pid/environ"
    [ -r "$envfile" ] || continue
    if tr '\0' '\n' < "$envfile" 2>/dev/null | grep -qx "LSB_JOBID=$LSB_JOBID"; then
        [ "$DRY_RUN" = 1 ] || kill -KILL "$pid" 2>/dev/null
        echo "$(date '+%Y-%m-%d %H:%M:%S') job $LSB_JOBID: GPU process $pid (dry_run=$DRY_RUN)" \
            >> "$LOG_FILE" 2>/dev/null
    fi
done
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `NVIDIA_SMI` | `nvidia-smi` | nvidia-smi command. |
| `PROC` | `/proc` | Location of procfs. |
| `DRY_RUN` | `0` | Set to 1 to report without killing. |
| `LOG_FILE` | `/var/log/lsf_gpu_cleanup.log` | Where actions are recorded on each host. |

## Install

```
cp kill-leftover-gpu-processes.sh /shared/lsf/scripts/kill-leftover-gpu-processes.sh && chmod 755 /shared/lsf/scripts/kill-leftover-gpu-processes.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
HOST_POST_EXEC = /shared/lsf/scripts/kill-leftover-gpu-processes.sh
badmin reconfig
# lsf.sudoers: this script needs root, so pre- and post-exec must run as root
LSB_PRE_POST_EXEC_USER=root
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 3 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- A process that clears its environment is not recognised.
- The nvidia-smi option used here is a standard one but was not re-checked against NVIDIA documentation for this collection.

{% endraw %}
