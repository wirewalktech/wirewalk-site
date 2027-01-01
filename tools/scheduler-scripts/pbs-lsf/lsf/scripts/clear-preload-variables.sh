#!/bin/bash
# clear-preload-variables.sh - Stop LD_PRELOAD leaking from login sessions into LSF jobs
#
# bsub copies the whole login environment into the job. Remote desktop and
# profiling wrappers set LD_PRELOAD to libraries that do not exist on the
# execution hosts, and every command in the job then prints loader errors or
# crashes.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated variables that must not reach jobs.
BLOCKED_VARS="LD_PRELOAD LD_AUDIT BASH_ENV"
# Set to 1 to reject instead of blanking.
REJECT=0
# ------------------------------------------------------------ END CONFIG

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

found=""
for var in $BLOCKED_VARS; do
    eval "value=\${$var:-}"
    # shellcheck disable=SC2154
    [ -n "$value" ] && found="$found $var"
done
[ -z "$found" ] && exit 0
if [ "$REJECT" = 1 ]; then
    reject "Your environment sets$found, which breaks programs on the execution" \
        "hosts. Unset it before bsub."
fi
for var in $found; do
    echo "$var=" >> "$LSB_SUB_MODIFY_ENVFILE"
done
echo "Note:$found cleared for this job (set in your login session)." >&2
exit 0
