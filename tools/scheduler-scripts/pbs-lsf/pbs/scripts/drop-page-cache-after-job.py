# drop-page-cache-after-job.py - Drop the page cache after whole-node PBS jobs
#
# After an I/O-heavy job most of a node's memory is page cache, spread
# unevenly over NUMA nodes. The next job then gets remote or fragmented memory
# and runs slower. Dropping the cache between whole-node jobs removes that
# run-to-run variation.
#
# Hook event: execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Queues whose jobs have the node to themselves.
WHOLE_NODE_QUEUES = ['wholenode', 'mpi']
# Kernel control file.
DROP_FILE = '/proc/sys/vm/drop_caches'
# 1 = page cache, 2 = dentries and inodes, 3 = both.
DROP_VALUE = '3'
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue not in WHOLE_NODE_QUEUES:
        e.accept()
    try:
        os.sync()
        with open(DROP_FILE, "w") as fh:
            fh.write(DROP_VALUE + "\n")
    except (IOError, OSError) as exc:
        pbs.logmsg(pbs.LOG_WARNING, "%s: cannot drop caches: %s" % (e.hook_name, exc))
    e.accept()


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
