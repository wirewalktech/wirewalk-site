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
