#!/bin/bash
# default-output-file.sh - Give LSF jobs an output file instead of mailing output
#
# A batch job submitted without -o has its whole output mailed to the user
# when it ends. On a cluster that means megabytes of mail per job array and a
# mail server that falls over.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Output file name; %J is the job ID and %I the array index.
OUT_PATTERN="lsf-%J.out"
# Pattern used for job arrays.
ARRAY_PATTERN="lsf-%J-%I.out"
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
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

is_bmod && exit 0
[ "$(parm LSB_SUB_INTERACTIVE)" = "Y" ] && exit 0
[ -n "$(parm LSB_SUB_OUT_FILE)" ] && exit 0
case "$(parm LSB_SUB_JOB_NAME)" in
    *\[*\]*) modify LSB_SUB_OUT_FILE "$ARRAY_PATTERN" ;;
    *)        modify LSB_SUB_OUT_FILE "$OUT_PATTERN" ;;
esac
exit 0
