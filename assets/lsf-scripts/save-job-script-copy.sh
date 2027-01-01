#!/bin/bash
# save-job-script-copy.sh - Keep a copy of every LSF job script
#
# When a user asks why a job from last month behaved differently, the script
# they submitted has usually been edited since. Keeping the job file as it was
# at run time answers the question.
#
# Kind: LSF pre-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Shared directory for archived job files. Users need to be able to create
# their own subdirectory (mode 1777), or pre-create one per user.
ARCHIVE_ROOT="/shared/lsf/job_scripts"
# Job files larger than this are not copied.
MAX_BYTES=1048576
# ------------------------------------------------------------ END CONFIG

# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi

src=${LSB_JOBFILENAME:-}
[ -n "$src" ] && [ -r "$src" ] || exit 0
size=$(wc -c < "$src" 2>/dev/null || echo 0)
[ "$size" -le "$MAX_BYTES" ] || exit 0
dest="$ARCHIVE_ROOT/$(id -un)"
umask 077
mkdir -p "$dest" 2>/dev/null || exit 0
cp -p -- "$src" "$dest/$job_tag" 2>/dev/null
exit 0
