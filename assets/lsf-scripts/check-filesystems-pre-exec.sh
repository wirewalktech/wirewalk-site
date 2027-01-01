#!/bin/bash
# check-filesystems-pre-exec.sh - Check required filesystems in an LSF pre-exec
#
# A host that lost its shared filesystem accepts jobs and fails each one in
# seconds, draining the queue. This pre-exec tests the mounts first; when it
# fails, LSF puts the job back and tries another host.
#
# Kind: LSF pre-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated paths that must be mount points.
REQUIRED_MOUNTS="/home /scratch"
# Also require a writable home directory.
CHECK_HOME=1
# Directory where a failure marker is left for a root-run health tool to act
# on. Must exist and be mode 1777.
MARKER_DIR="/var/tmp/lsf_health"
# ------------------------------------------------------------ END CONFIG

fail() {
    if [ -d "$MARKER_DIR" ]; then
        echo "$(date +%s) job ${LSB_JOBID:-?}: $1" > "$MARKER_DIR/fs_check_failed" 2>/dev/null
    fi
    echo "pre-exec on $(hostname): $1" >&2
    exit 1
}
for path in $REQUIRED_MOUNTS; do
    mountpoint -q "$path" || fail "$path is not mounted"
done
if [ "$CHECK_HOME" = 1 ]; then
    home=${HOME:-}
    if [ -z "$home" ] || [ ! -d "$home" ] || [ ! -w "$home" ]; then
        fail "home directory ${home:-unset} is missing or not writable"
    fi
fi
exit 0
