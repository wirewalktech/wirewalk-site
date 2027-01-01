#!/bin/bash
# drop-page-cache-post-exec.sh - Drop the page cache after exclusive LSF jobs
#
# After an I/O-heavy job most of a host's memory is page cache, spread
# unevenly across NUMA nodes, and the next job gets remote memory and runs
# slower. Dropping the cache between exclusive jobs removes that variation.
#
# Kind: LSF host post-exec
# Interface names checked against the IBM Spectrum LSF 10.1 documentation.
# Not tested on a live LSF cluster. Test with a non-production queue first.

# ---------------------------------------------------------------- CONFIG
# Space-separated queues whose jobs have hosts to themselves.
EXCLUSIVE_QUEUES="wholehost benchmark"
# Kernel control file.
DROP_FILE="/proc/sys/vm/drop_caches"
# 1 = page cache, 2 = dentries and inodes, 3 = both.
DROP_VALUE=3
# ------------------------------------------------------------ END CONFIG

case " $EXCLUSIVE_QUEUES " in
    *" ${LSB_QUEUE:-} "*) ;;
    *) exit 0 ;;
esac
[ -n "${LSB_QUEUE:-}" ] || exit 0
sync
echo "$DROP_VALUE" > "$DROP_FILE" 2>/dev/null
exit 0
