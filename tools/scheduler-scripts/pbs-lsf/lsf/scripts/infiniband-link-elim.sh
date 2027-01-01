#!/bin/bash
# infiniband-link-elim.sh - Report InfiniBand link state to LSF with an elim
#
# A host with a dead fabric port runs serial jobs normally but hangs every MPI
# job that includes it. Reporting the active port count lets parallel queues
# select only hosts with a working link.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="ib_active"
# sysfs files holding the port state, for example '4: ACTIVE'.
PORT_GLOB="/sys/class/infiniband/*/ports/*/state"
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

has_ports() {
    # shellcheck disable=SC2086
    for f in $PORT_GLOB; do
        [ -e "$f" ] && return 0
    done
    return 1
}
has_ports || exit "${ELIM_ABORT_VALUE:-97}"
while :; do
    active=0
    # shellcheck disable=SC2086
    for f in $PORT_GLOB; do
        [ -r "$f" ] || continue
        grep -q ACTIVE "$f" 2>/dev/null && active=$((active + 1))
    done
    report="1 $RESOURCES $active"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
