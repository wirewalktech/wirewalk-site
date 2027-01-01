#!/bin/bash
# clean-user-files-in-tmp.sh - Clean a user's /tmp and /dev/shm files after LSF jobs
#
# Files left in /dev/shm use memory until the host reboots, and /tmp fills
# until jobs fail. This post-exec clears a user's files when their last
# process on the host is gone, so other jobs of the same user are not
# disturbed.
#
# Kind: LSF host post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated directories to clean.
CLEAN_DIRS="/tmp /dev/shm /var/tmp"
# Never clean files of users below this UID.
MIN_UID=1000
# pgrep command.
PGREP="pgrep"
# ------------------------------------------------------------ END CONFIG

user=${USER:-$(id -un)}
uid=$(id -u "$user" 2>/dev/null) || exit 0
[ "$uid" -ge "$MIN_UID" ] || exit 0
# Other processes of this user (another job, an ssh session): leave files alone.
others=$("$PGREP" -u "$uid" 2>/dev/null | grep -vx -e "$$" -e "$PPID" | head -n 1)
[ -n "$others" ] && exit 0
for top in $CLEAN_DIRS; do
    [ -d "$top" ] || continue
    find "$top" -mindepth 1 -maxdepth 1 -user "$uid" -exec rm -rf -- {} + 2>/dev/null
done
exit 0
