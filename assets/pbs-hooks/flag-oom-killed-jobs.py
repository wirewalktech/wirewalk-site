# flag-oom-killed-jobs.py - Record when the kernel OOM killer hit a PBS job
#
# A job killed for memory usually just shows exit status 137 and the user
# assumes the node crashed. The cgroup keeps a count of OOM kills, and this
# hook turns that count into a message in the job's log and, optionally, its
# stderr.
#
# Hook event: execjob_epilogue
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Path of memory.events for a job; {jobid} is replaced. Adjust to your cgroup
# layout.
EVENTS_TEMPLATE = '/sys/fs/cgroup/pbs_jobs.service/jobid/{jobid}/memory.events'
# Also tell the user in the job's stderr file.
WRITE_TO_STDERR = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def main(e):
    job = e.job
    jid = str(job.id)
    kills = 0
    try:
        with open(EVENTS_TEMPLATE.format(jobid=jid)) as fh:
            for line in fh:
                parts = line.split()
                if len(parts) == 2 and parts[0] == "oom_kill":
                    kills = int(parts[1])
    except (IOError, OSError, ValueError):
        e.accept()
    if kills <= 0:
        e.accept()
    msg = ("out of memory on %s: the kernel killed %d process(es) of this job "
           "(requested mem=%s)" % (pbs.get_local_nodename(), kills,
                                   _rl(job, "mem")))
    pbs.logjobmsg(jid, "%s: %s" % (e.hook_name, msg))
    path = job.stderr_file() if job.in_ms_mom() else None
    if WRITE_TO_STDERR and path and os.path.isfile(path):
        try:
            with open(path, "a") as fh:
                fh.write("\nPBS: " + msg + "\n")
        except (IOError, OSError):
            pass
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
