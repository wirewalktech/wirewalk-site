#!/bin/bash
# node-power-elim.sh - Report host power draw to LSF with an elim
#
# To manage a power budget you first need to see power next to the scheduler's
# view of each host. This elim turns the RAPL energy counters into watts and
# reports them where lsload and resource requirements can use them.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Name of the resource, as defined in lsf.shared.
RESOURCES="power_w"
# Package energy counters in microjoules.
RAPL_GLOB="/sys/class/powercap/intel-rapl:[0-9]*/energy_uj"
# Seconds between reports (not less than 15).
INTERVAL=30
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

energy_uj() {
    # shellcheck disable=SC2086
    cat $RAPL_GLOB 2>/dev/null | awk '$1 ~ /^[0-9]+$/ { s += $1; n++ }
                                      END { if (!n) exit 1; printf "%.0f", s }'
}
last_e=$(energy_uj) || exit "${ELIM_ABORT_VALUE:-97}"
last_t=$(date +%s)
watts=0
while :; do
    now_e=$(energy_uj) || now_e=$last_e
    now_t=$(date +%s)
    if [ "$now_t" -gt "$last_t" ] && [ "$now_e" -ge "$last_e" ]; then
        watts=$(( (now_e - last_e) / 1000000 / (now_t - last_t) ))
    fi
    last_e=$now_e
    last_t=$now_t
    report="1 $RESOURCES $watts"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
