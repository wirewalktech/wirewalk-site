#!/bin/bash
# set-cpu-governor-pre-post.sh - Switch the CPU governor around exclusive LSF jobs
#
# Idle hosts waste power under the performance governor, and busy hosts lose
# speed under a power-saving one. Tying the governor to job start and end
# gives full speed for jobs and lower draw between them.
#
# Kind: LSF host pre-exec and post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues whose jobs have hosts to themselves.
EXCLUSIVE_QUEUES="wholehost benchmark"
# Governor while a job runs.
BUSY_GOVERNOR="performance"
# Governor when the host is idle.
IDLE_GOVERNOR="powersave"
# sysfs files to write.
GOVERNOR_GLOB="/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor"
# ------------------------------------------------------------ END CONFIG

[ -n "${LSB_QUEUE:-}" ] || exit 0
case " $EXCLUSIVE_QUEUES " in *" $LSB_QUEUE "*) ;; *) exit 0 ;; esac
case "${1:-}" in
    begin) governor=$BUSY_GOVERNOR ;;
    end)   governor=$IDLE_GOVERNOR ;;
    *)     echo "usage: $0 begin|end" >&2; exit 0 ;;
esac
# shellcheck disable=SC2086
for f in $GOVERNOR_GLOB; do
    [ -w "$f" ] && echo "$governor" > "$f" 2>/dev/null
done
exit 0
