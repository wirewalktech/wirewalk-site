#!/bin/bash
# throttle-submission-rate.sh - Throttle LSF job submissions per user per minute
#
# A shell loop that calls bsub ten thousand times slows mbatchd for everyone.
# This esub catches runaway loops by limiting how many submissions a user can
# make per minute.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Submissions allowed per user per window.
MAX_PER_WINDOW=60
# Length of the window.
WINDOW_SECONDS=60
# Directory for per-user state files on the submission host. Create it with
# mode 1777.
STATE_DIR="/var/tmp/lsf_submit_rate"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}
# Reject the job. An esub that aborts must not write to the modify files.
reject() {
    echo "$*" >&2
    exit "${LSB_SUB_ABORT_VALUE:-97}"
}
# Change one bsub option for this job.
modify() {
    if printf '%s' "$2" | grep -Eq '^(Y|N|SUB_RESET|[0-9]+)$'; then
        echo "$1=$2" >> "$LSB_SUB_MODIFY_FILE"
    else
        echo "$1=\"$2\"" >> "$LSB_SUB_MODIFY_FILE"
    fi
}
# bmod and brestart also run esubs; their parameter file holds only the
# options being changed, so "option is missing" checks must skip them.
is_bmod() {
    [ "$(parm LSB_SUB_MODIFY)" = "Y" ] || [ "$(parm LSB_SUB_RESTART)" = "Y" ]
}

USER_NAME=$(id -un)

is_bmod && exit 0
[ -d "$STATE_DIR" ] && [ -w "$STATE_DIR" ] || exit 0
state="$STATE_DIR/$USER_NAME"
now=$(date +%s)
recent=""
count=0
if [ -r "$state" ]; then
    while read -r stamp; do
        case "$stamp" in ''|*[!0-9]*) continue ;; esac
        if [ $((now - stamp)) -lt "$WINDOW_SECONDS" ]; then
            recent="$recent$stamp
"
            count=$((count + 1))
        fi
    done < "$state"
fi
if [ "$count" -ge "$MAX_PER_WINDOW" ]; then
    reject "Too many submissions: $count in the last $WINDOW_SECONDS seconds." \
        "Use a job array (bsub -J \"name[1-N]\") for many similar jobs."
fi
printf '%s%s\n' "$recent" "$now" > "$state"
exit 0
