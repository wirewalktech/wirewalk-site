#!/bin/bash
# create-job-scratch-dir.sh - Create a per-job scratch directory in an LSF pre-exec
#
# Jobs that share one scratch directory overwrite each other's files and leave
# debris nobody owns. A directory per job keeps runs apart and makes cleanup a
# single delete in the post-exec.
#
# Kind: LSF pre-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Host-local directory that holds per-user, per-job directories. Users need
# write access to their own subdirectory or the root must be mode 1777.
SCRATCH_ROOT="/scratch/local"
# ------------------------------------------------------------ END CONFIG

# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi

dir="$SCRATCH_ROOT/$(id -un)/$job_tag"
umask 077    # the per-user parent and the job directory are both private
if ! mkdir -p "$dir" 2>/dev/null; then
    echo "pre-exec: cannot create $dir on $(hostname)" >&2
    exit 1
fi
exit 0
