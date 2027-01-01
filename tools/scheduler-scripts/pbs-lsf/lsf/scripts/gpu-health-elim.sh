#!/bin/bash
# gpu-health-elim.sh - Report GPU temperature and ECC errors to LSF with an elim
#
# GPU faults usually show as rising temperatures or ECC counts before jobs
# begin to fail. Publishing both as load indices lets you see them in lsload,
# select against them in queues and alert on them.
#
# Kind: LSF elim
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Names of the two resources, in this order, as defined in lsf.shared.
RESOURCES="gpu_maxtemp gpu_ecc"
# nvidia-smi command.
NVIDIA_SMI="nvidia-smi"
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

command -v "$NVIDIA_SMI" > /dev/null 2>&1 || exit "${ELIM_ABORT_VALUE:-97}"
# shellcheck disable=SC2086
set -- $RESOURCES
temp_name=$1
ecc_name=$2
while :; do
    values=$("$NVIDIA_SMI" --query-gpu=temperature.gpu,ecc.errors.uncorrected.volatile.total \
        --format=csv,noheader,nounits 2>/dev/null |
        awk -F', *' '$1 ~ /^[0-9]+$/ { if ($1 > t) t = $1 }
                     $2 ~ /^[0-9]+$/ { e += $2 }
                     END { printf "%d %d", t, e }')
    # shellcheck disable=SC2086
    set -- ${values:-0 0}
    report="2 $temp_name ${1:-0} $ecc_name ${2:-0}"
    # Exit if LIM has gone away (the write fails), so no orphan elim remains.
    echo "$report" || exit 1
    sleep "$INTERVAL"
done
