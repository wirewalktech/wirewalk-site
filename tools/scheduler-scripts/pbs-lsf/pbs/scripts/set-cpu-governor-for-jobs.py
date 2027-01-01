# set-cpu-governor-for-jobs.py - Switch the CPU governor when PBS jobs start and end
#
# Idle nodes waste power under the performance governor, and busy nodes lose
# speed under a power-saving one. Tying the governor to job start and end
# gives full speed for jobs and lower draw in between.
#
# Hook event: execjob_begin,execjob_end
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import glob
import pbs

# ---------------------------------------------------------------- CONFIG
# Queues whose jobs have the node to themselves.
WHOLE_NODE_QUEUES = ['wholenode', 'mpi']
# Governor while a job runs.
BUSY_GOVERNOR = 'performance'
# Governor when the node is idle.
IDLE_GOVERNOR = 'powersave'
# sysfs files to write.
GOVERNOR_GLOB = '/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor'
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue not in WHOLE_NODE_QUEUES:
        e.accept()
    governor = BUSY_GOVERNOR if e.type == pbs.EXECJOB_BEGIN else IDLE_GOVERNOR
    failed = 0
    for path in glob.glob(GOVERNOR_GLOB):
        try:
            with open(path, "w") as fh:
                fh.write(governor)
        except (IOError, OSError):
            failed += 1
    if failed:
        pbs.logmsg(pbs.LOG_WARNING, "%s: could not set governor on %d CPUs"
                   % (e.hook_name, failed))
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
