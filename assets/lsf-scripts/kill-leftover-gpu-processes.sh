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
