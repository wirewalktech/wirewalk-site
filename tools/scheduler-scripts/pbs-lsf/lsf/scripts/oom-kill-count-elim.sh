#!/bin/bash
# oom-kill-count-elim.sh - Report recent OOM kills per host to LSF with an elim
#
# When the kernel OOM killer fires, jobs die with a bare exit code and users
# assume the host crashed. An index that shows which hosts are killing
# processes right now points straight at memory overcommit.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="oom_kills"
# File holding the oom_kill counter.
VMSTAT="/proc/vmstat"
# Seconds between reports (not less than 15).
INTERVAL=60
# ------------------------------------------------------------ END CONFIG

# LIM sets LSF_RESOURCES to the external resources it expects from this host.
# If none of ours is listed, exit with ELIM_ABORT_VALUE so MELIM does not
# restart this elim here.
if [ -n "${LSF_RESOURCES:-}" ]; then
    wanted=0
    for name in $RESOURCES; do
        case " $LSF_RESOURCES " in *" $name "*) wanted=1 ;; esac
    done
    [ "$wanted" = 1 ] || exit "${ELIM_ABORT_VALUE:-97}"
fi

read_count() {
    awk '$1 == "oom_kill" { print $2; found = 1 } END { if (!found) exit 1 }' "$VMSTAT" 2>/dev/null
}
previous=$(read_count) || exit "${ELIM_ABORT_VALUE:-97}"
while :; do
    current=$(read_count) || current=$previous
    delta=$((current - previous))
    [ "$delta" -lt 0 ] && delta=0
    previous=$current
    report="1 $RESOURCES $delta"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
