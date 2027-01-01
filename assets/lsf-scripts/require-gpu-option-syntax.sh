#!/bin/bash
# require-gpu-option-syntax.sh - Require bsub -gpu instead of raw ngpus rusage strings
#
# GPU requests hidden in a -R rusage string bypass the -gpu handling that sets
# exclusivity, MPS and GPU affinity, and other policy scripts cannot read them
# reliably. This esub asks users to use -gpu.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues where rusage-style GPU requests are still accepted.
EXEMPT_QUEUES=""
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
# True if word $2 is in the space-separated list $1.
in_list() {
    [ -n "$2" ] || return 1
    case " $1 " in *" $2 "*) return 0 ;; esac
    return 1
}

resreq=$(parm LSB_SUB_RES_REQ)
case "$resreq" in
    *ngpus_physical*|*ngpus_shared*|*ngpus_excl_p*) ;;
    *) exit 0 ;;
esac
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
n=$(printf '%s' "$resreq" | sed -n 's/.*ngpus_[a-z_]*= *\([0-9][0-9]*\).*/\1/p')
reject "Request GPUs with the -gpu option, not in -R. For example:" \
    "bsub -gpu \"num=${n:-1}\" ..."
