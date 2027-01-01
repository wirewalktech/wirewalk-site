#!/bin/bash
# filesystem-latency-elim.sh - Report shared filesystem latency to LSF with an elim
#
# A mount can be present and still unusably slow from one host, because of a
# bad link or a stuck client. Timing a real operation from each host exposes
# that, and the index can steer I/O-heavy jobs away.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="fs_lat_ms"
# Directory on the filesystem to probe.
PROBE_PATH="/scratch"
# Seconds before the probe is abandoned.
TIMEOUT_S=10
# Value reported when the probe times out or fails.
TIMEOUT_MS=99999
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
    start=$(date +%s%N)
    if timeout "$TIMEOUT_S" stat "$PROBE_PATH" > /dev/null 2>&1; then
        end=$(date +%s%N)
        latency=$(( (end - start) / 1000000 ))
    else
        latency=$TIMEOUT_MS
    fi
    report="1 $RESOURCES $latency"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
