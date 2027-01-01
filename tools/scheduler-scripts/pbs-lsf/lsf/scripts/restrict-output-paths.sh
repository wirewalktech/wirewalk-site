#!/bin/bash
# restrict-output-paths.sh - Reject LSF jobs whose output cannot be delivered
#
# A job submitted from /tmp on a login host, or with -o pointing there, runs
# to the end and then loses its output because that path is different on the
# execution host. This esub catches the mistake at submission.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated directories that are not shared with the execution hosts.
LOCAL_ONLY_PREFIXES="/tmp /var/tmp /dev/shm /run"
# Also check the directory bsub was run from when no -cwd is given.
CHECK_SUBMIT_DIR=1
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

is_local() {
    for prefix in $LOCAL_ONLY_PREFIXES; do
        case "$1" in "$prefix"|"$prefix"/*) return 0 ;; esac
    done
    return 1
}
cwd=$(parm LSB_SUB3_CWD)
if [ -z "$cwd" ]; then
    [ "$CHECK_SUBMIT_DIR" = 1 ] || cwd=/
    cwd=${cwd:-$PWD}
fi
for opt in LSB_SUB_OUT_FILE LSB_SUB_ERR_FILE LSB_SUB4_OUTDIR; do
    path=$(parm "$opt")
    [ -z "$path" ] && continue
    case "$path" in /*) ;; *) path="$cwd/$path" ;; esac
    if is_local "$path"; then
        reject "Output path $path is on node-local storage and cannot be delivered." \
            "Use a shared filesystem."
    fi
done
if [ "$(parm LSB_SUB_INTERACTIVE)" != "Y" ] && is_local "$cwd"; then
    reject "The job would run in $cwd, which is node-local. Submit from a shared" \
        "directory or use -cwd."
fi
exit 0
