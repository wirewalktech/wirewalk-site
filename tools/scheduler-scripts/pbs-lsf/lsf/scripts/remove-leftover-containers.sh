#!/bin/bash
# remove-leftover-containers.sh - Remove containers an LSF job left running
#
# Containers started through a daemon-based runtime are children of the
# daemon, not of the job, so they keep running after LSF has cleaned up the
# job's own processes. This post-exec removes them by label.
#
# Kind: LSF host post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Container CLI: docker or podman.
RUNTIME="docker"
# Label your launch wrapper puts on containers, with the job ID as value.
LABEL="lsf_jobid"
# ------------------------------------------------------------ END CONFIG

# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi

[ -n "${LSB_JOBID:-}" ] || exit 0
command -v "$RUNTIME" > /dev/null 2>&1 || exit 0
ids=$("$RUNTIME" ps -a -q --filter "label=$LABEL=$job_tag" 2>/dev/null) || exit 0
for id in $ids; do
    "$RUNTIME" rm -f "$id" > /dev/null 2>&1
done
exit 0
