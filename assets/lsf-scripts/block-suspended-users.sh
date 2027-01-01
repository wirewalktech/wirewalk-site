#!/bin/bash
# block-suspended-users.sh - Block LSF submissions from suspended users
#
# When an account is suspended from the batch system the user should see why,
# not a bare permission error. This esub reads a small file of suspended
# users, reasons and optional end dates.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Lines of 'user YYYY-MM-DD|- reason text'. '-' means no expiry.
SUSPEND_FILE="/shared/lsf/site/suspended_users"
# Who to contact, shown in the message.
CONTACT="the administrators"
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

USER_NAME=$(id -un)

[ -r "$SUSPEND_FILE" ] || exit 0
today=$(date +%Y-%m-%d)
while read -r user until reason; do
    [ "$user" = "$USER_NAME" ] || continue
    if [ "$until" != "-" ] && [ "$until" \< "$today" ]; then
        continue
    fi
    reject "Your account is suspended from submitting jobs: ${reason:-no reason recorded}." \
        "Contact $CONTACT."
done < "$SUSPEND_FILE"
exit 0
