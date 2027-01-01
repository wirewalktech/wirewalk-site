---
layout: script
title: "Check GPU health in an LSF pre-exec"
seo_title: "Check GPU health in an LSF pre-exec"
description: "LSF pre-exec script for GPU queues that runs nvidia-smi on the execution host and requeues the job if GPUs do not answer or report ECC errors."
summary: "A GPU that has fallen off the bus makes every job sent to that host fail in its first seconds, and LSF keeps sending more. This pre-exec tests the GPUs first and sends the job back to the queue when they are not usable."
lib: lsf-scripts
lib_title: "LSF esub and elim scripts"
category: health-checks
category_title: "Host health checks"
kind_label: "LSF pre-exec"
code_language: bash
filename: "check-gpus-pre-exec.sh"
download: /assets/lsf-scripts/check-gpus-pre-exec.sh
verified: "IBM Spectrum LSF 10.1.0 documentation"
scheduler: LSF
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["lsf gpu health check", "lsf pre-exec nvidia-smi", "lsf requeue job gpu failure", "lsf bad gpu host"]
related:
  - { slug: check-filesystems-pre-exec, title: "Check required filesystems in an LSF pre-exec" }
  - { slug: gpu-health-elim, title: "Report GPU temperature and ECC errors to LSF with an elim" }
  - { slug: close-hosts-on-failed-health, title: "Close LSF hosts that fail a health check and reopen them" }
  - { slug: block-user-pre-exec, title: "Block job-level pre-exec and post-exec commands in LSF" }
---
{% raw %}
## What it does

- Runs nvidia-smi with a timeout and counts the GPUs that answer.
- Fails if the command errors, if fewer than MIN_GPUS answer, or if any GPU reports uncorrected ECC errors.
- On failure leaves a marker for the host-closing tool and exits non-zero so LSF requeues the job.

## The script

[Download check-gpus-pre-exec.sh](/assets/lsf-scripts/check-gpus-pre-exec.sh){: .download-link} 35 lines, Bash.

```bash
#!/bin/bash
# check-gpus-pre-exec.sh - Check GPU health in an LSF pre-exec
#
# A GPU that has fallen off the bus makes every job sent to that host fail in
# its first seconds, and LSF keeps sending more. This pre-exec tests the GPUs
# first and sends the job back to the queue when they are not usable.
#
# Kind: LSF pre-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# nvidia-smi command.
NVIDIA_SMI="nvidia-smi"
# GPUs that must answer on the host.
MIN_GPUS=1
# Seconds to wait for nvidia-smi.
TIMEOUT=30
# Directory where a failure marker is left. Must exist and be mode 1777.
MARKER_DIR="/var/tmp/lsf_health"
# ------------------------------------------------------------ END CONFIG

fail() {
    [ -d "$MARKER_DIR" ] && echo "$(date +%s) job ${LSB_JOBID:-?}: $1" > "$MARKER_DIR/gpu_check_failed" 2>/dev/null
    echo "pre-exec on $(hostname): $1" >&2
    exit 1
}
out=$(timeout "$TIMEOUT" "$NVIDIA_SMI" \
    --query-gpu=index,ecc.errors.uncorrected.volatile.total \
    --format=csv,noheader,nounits 2>/dev/null) || fail "nvidia-smi failed"
count=$(printf '%s\n' "$out" | grep -c '^[0-9]')
[ "$count" -ge "$MIN_GPUS" ] || fail "$count GPU(s) answer, $MIN_GPUS expected"
bad=$(printf '%s\n' "$out" | awk -F', *' '$2 ~ /^[0-9]+$/ && $2 > 0 { print $1 }' | tr '\n' ' ')
[ -z "$bad" ] || fail "uncorrected ECC errors on GPU(s) $bad"
exit 0
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `NVIDIA_SMI` | `nvidia-smi` | nvidia-smi command. |
| `MIN_GPUS` | `1` | GPUs that must answer on the host. |
| `TIMEOUT` | `30` | Seconds to wait for nvidia-smi. |
| `MARKER_DIR` | `/var/tmp/lsf_health` | Directory where a failure marker is left. Must exist and be mode 1777. |

## Install

```
cp check-gpus-pre-exec.sh /shared/lsf/scripts/check-gpus-pre-exec.sh && chmod 755 /shared/lsf/scripts/check-gpus-pre-exec.sh
# lsb.queues, inside the queue's Begin Queue ... End Queue:
PRE_EXEC = /shared/lsf/scripts/check-gpus-pre-exec.sh
badmin reconfig
```

## How it was checked

Not run on a live LSF cluster. bash -n and shellcheck, then 4 cases run with a fabricated job environment and external commands stubbed on PATH, checking exit code and side effects.

## Things to know

- The nvidia-smi query fields are standard ones but were not re-checked against NVIDIA documentation for this collection; run the command by hand on one of your hosts first.
- nvidia-smi can take several seconds on a loaded host, which is added to every job start in the queue.

{% endraw %}
