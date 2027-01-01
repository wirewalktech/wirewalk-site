#!/bin/bash
# filesystem-mounted-elim.sh - Report missing filesystem mounts to LSF with an elim
#
# A host that loses a shared filesystem keeps accepting jobs and fails them
# all. With a load index that turns 0 when a mount is missing, a queue-level
# select keeps jobs away without anyone closing the host by hand.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="fs_ok"
# Space-separated paths that must be mount points.
REQUIRED_MOUNTS="/home /scratch"
# Seconds allowed for each mount test.
CHECK_TIMEOUT=10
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

while :; do
    ok=1
    for path in $REQUIRED_MOUNTS; do
        timeout "$CHECK_TIMEOUT" mountpoint -q "$path" 2>/dev/null || ok=0
    done
    report="1 $RESOURCES $ok"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
