#!/bin/bash
# restrict-host-selection.sh - Stop LSF users pinning jobs to specific hosts
#
# Users who learn which hosts are fastest start pinning every job to them with
# -m, which unbalances the cluster and breaks when those hosts are down. This
# esub limits -m to host groups you publish.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated host group names users may pass to -m.
ALLOWED_GROUPS="cpu_hosts gpu_hosts himem_hosts"
# Space-separated users who may name any host.
EXEMPT_USERS="lsfadmin"
# Space-separated queues where -m is unrestricted.
EXEMPT_QUEUES="admin"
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

USER_NAME=$(id -un)

hosts=$(parm LSB_SUB_HOSTS)
[ -z "$hosts" ] && exit 0
in_list "$EXEMPT_USERS" "$USER_NAME" && exit 0
in_list "$EXEMPT_QUEUES" "$(parm LSB_SUB_QUEUE)" && exit 0
for entry in $hosts; do
    name=${entry%%[+!]*}
    if ! in_list "$ALLOWED_GROUPS" "$name"; then
        reject "bsub -m '$name' is not allowed. Use a host group: $ALLOWED_GROUPS"
    fi
done
exit 0
