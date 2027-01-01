#!/bin/bash
# set-thread-count-from-slots.sh - Set OMP_NUM_THREADS from the LSF slot count
#
# OpenMP programs start one thread per core of the host unless told otherwise,
# so a 4-slot job on a 64-core host runs 64 threads. This esub sets the thread
# count to the slots requested when the job stays on one host.
#
# Kind: LSF esub
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Other variables to set to the same value.
EXTRA_VARS="MKL_NUM_THREADS OPENBLAS_NUM_THREADS"
# Only set the variables when the job has span[hosts=1] or one slot.
REQUIRE_SINGLE_HOST=1
# ------------------------------------------------------------ END CONFIG

# Read one bsub option from the parameter file. The file is parsed, not
# sourced, so text inside a job name or command line is never executed.
parm() {
    [ -r "${LSB_SUB_PARM_FILE:-}" ] || return 0
    sed -n "s/^$1=//p" "$LSB_SUB_PARM_FILE" | tail -n 1 | sed 's/^"\(.*\)"$/\1/'
}
# bmod and brestart also run esubs; their parameter file holds only the
# options being changed, so "option is missing" checks must skip them.
is_bmod() {
    [ "$(parm LSB_SUB_MODIFY)" = "Y" ] || [ "$(parm LSB_SUB_RESTART)" = "Y" ]
}

is_bmod && exit 0
[ -n "${OMP_NUM_THREADS:-}" ] && exit 0
n=$(parm LSB_SUB_NUM_PROCESSORS)
case "${n:-1}" in *[!0-9]*) exit 0 ;; esac
n=${n:-1}
if [ "$REQUIRE_SINGLE_HOST" = 1 ] && [ "$n" -gt 1 ]; then
    case "$(parm LSB_SUB_RES_REQ)" in
        *span\[hosts=1\]*) ;;
        *) exit 0 ;;
    esac
fi
for var in OMP_NUM_THREADS $EXTRA_VARS; do
    echo "$var=$n" >> "$LSB_SUB_MODIFY_ENVFILE"
done
exit 0
