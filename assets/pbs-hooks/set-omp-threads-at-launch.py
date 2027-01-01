# set-omp-threads-at-launch.py - Set OMP_NUM_THREADS from the PBS allocation
#
# OpenMP and BLAS libraries default to one thread per core on the whole node,
# so a 4-core job on a 128-core node starts 128 threads. This hook sets the
# thread count to the cores the job was actually given on that host.
#
# Hook event: execjob_launch
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Environment variables to set.
THREAD_VARS = ['OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS']
# Overwrite values the user already set.
OVERRIDE = False
# ------------------------------------------------------------ END CONFIG


def main(e):
    ncpus = 0
    for name in e.vnode_list.keys():
        try:
            val = e.vnode_list[name].resources_available["ncpus"]
        except Exception:
            val = None
        if val:
            ncpus += int(val)
    if ncpus <= 0:
        e.accept()
    for var in THREAD_VARS:
        if OVERRIDE or var not in e.env:
            e.env[var] = str(ncpus)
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
