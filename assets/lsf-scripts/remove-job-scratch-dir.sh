#!/bin/bash
# remove-job-scratch-dir.sh - Remove the per-job scratch directory in an LSF post-exec
#
# Local scratch fills within days if job directories are not removed, and the
# next job then fails for lack of space. This post-exec removes each job's
# directory when the job leaves the host.
#
# Kind: LSF post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Host-local directory that holds per-user, per-job directories.
SCRATCH_ROOT="/scratch/local"
# Set to 1 to keep the directory when the job exited non-zero.
KEEP_ON_FAILURE=0
# ------------------------------------------------------------ END CONFIG

# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi

[ -n "${LSB_JOBID:-}" ] || exit 0
dir="$SCRATCH_ROOT/$(id -un)/$job_tag"
[ -d "$dir" ] && [ ! -L "$dir" ] || exit 0
case "$dir" in "$SCRATCH_ROOT"/*/*) ;; *) exit 0 ;; esac
# A requeued job will run again and may be given the same host.
[ -n "${LSB_JOBPEND:-}" ] && exit 0
if [ "$KEEP_ON_FAILURE" = 1 ] && [ "${LSB_JOBEXIT_STAT:-0}" != "0" ]; then
    exit 0
fi
rm -rf -- "$dir"
exit 0
