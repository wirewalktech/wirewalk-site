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
