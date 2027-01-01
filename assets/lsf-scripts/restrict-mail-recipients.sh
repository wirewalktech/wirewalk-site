#!/bin/bash
# restrict-mail-recipients.sh - Restrict LSF job mail to approved domains
#
# bsub -u accepts any address, which turns a large job array with
# notifications into a way to flood an outside mailbox through your relay.
# This esub limits recipients to your own domains.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated mail domains jobs may send to.
ALLOWED_DOMAINS="example.org"
# Accept addresses without a domain.
ALLOW_LOCAL=1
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

addrs=$(parm LSB_SUB_MAIL_USER)
[ -z "$addrs" ] && exit 0
for addr in $(printf '%s' "$addrs" | tr ',' ' '); do
    case "$addr" in
        *@*) domain=$(printf '%s' "${addr##*@}" | tr 'A-Z' 'a-z') ;;
        *)  [ "$ALLOW_LOCAL" = 1 ] && continue
            reject "Mail address '$addr' has no domain." ;;
    esac
    ok=0
    for allowed in $ALLOWED_DOMAINS; do
        case "$domain" in "$allowed"|*."$allowed") ok=1 ;; esac
    done
    if [ "$ok" = 0 ]; then
        reject "Job mail to '$addr' is not allowed; use an address at: $ALLOWED_DOMAINS"
    fi
done
exit 0
