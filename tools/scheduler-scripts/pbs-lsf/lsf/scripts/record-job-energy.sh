#!/bin/bash
# record-job-energy.sh - Record CPU energy per LSF job with RAPL counters
#
# Energy per job is the basis for efficiency reports and energy-aware
# charging, and on Intel and AMD hosts the CPU packages already count it. This
# script takes the counter difference over the job's life on each host.
#
# Kind: LSF host pre-exec and post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Package energy counters in microjoules.
RAPL_GLOB="/sys/class/powercap/intel-rapl:[0-9]*/energy_uj"
# Counter ranges, used to correct wrap-around.
RAPL_MAX_GLOB="/sys/class/powercap/intel-rapl:[0-9]*/max_energy_range_uj"
# Per-host directory for start readings.
STATE_DIR="/var/tmp/lsf_energy"
# syslog tag.
TAG="lsf-energy"
# logger command.
LOGGER="logger"
# ------------------------------------------------------------ END CONFIG

# One name for the job, with the array index when there is one.
job_tag="${LSB_JOBID:-unknown}"
if [ -n "${LSB_JOBINDEX:-}" ] && [ "${LSB_JOBINDEX:-0}" != "0" ]; then
    job_tag="${job_tag}.${LSB_JOBINDEX}"
fi

sum_files() {
    total=0
    found=0
    # shellcheck disable=SC2086
    for f in $1; do
        [ -r "$f" ] || continue
        v=$(cat "$f" 2>/dev/null)
        case "$v" in ''|*[!0-9]*) continue ;; esac
        total=$((total + v))
        found=1
    done
    [ "$found" = 1 ] && echo "$total"
}
now=$(sum_files "$RAPL_GLOB")
[ -n "$now" ] || exit 0          # no RAPL on this host
state="$STATE_DIR/$job_tag"
case "${1:-}" in
    begin)
        mkdir -p "$STATE_DIR" 2>/dev/null
        echo "$now" > "$state" 2>/dev/null
        ;;
    end)
        start=$(cat "$state" 2>/dev/null)
        rm -f -- "$state"
        case "$start" in ''|*[!0-9]*) exit 0 ;; esac
        delta=$((now - start))
        if [ "$delta" -lt 0 ]; then
            span=$(sum_files "$RAPL_MAX_GLOB")
            delta=$((delta + ${span:-0}))
        fi
        "$LOGGER" -t "$TAG" -- "job=$job_tag host=$(hostname) user=$(id -un) joules=$((delta / 1000000))" 2>/dev/null
        ;;
    *)
        echo "usage: $0 begin|end" >&2
        exit 0
        ;;
esac
exit 0
