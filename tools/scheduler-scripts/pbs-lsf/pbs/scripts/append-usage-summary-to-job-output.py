# append-usage-summary-to-job-output.py - Append a resource usage summary to PBS job output
#
# Most users never run qstat -xf on a finished job, so they keep asking for
# ten times the memory and cores they use. Putting the numbers at the bottom
# of every output file makes over-requests visible.
#
# Hook event: execjob_epilogue
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# First line of the appended block.
HEADER = '---- PBS job summary ----'
# Queues whose jobs get no summary.
SKIP_QUEUES = ['interactive']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _ru(job, name):
    try:
        return job.resources_used[name]
    except Exception:
        return None


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if not job.in_ms_mom() or queue in SKIP_QUEUES or job.interactive:
        e.accept()
    path = job.stdout_file()
    if not path or not os.path.isfile(path):
        e.accept()
    wall, cput = _ru(job, "walltime"), _ru(job, "cput")
    ncpus = _ru(job, "ncpus") or _rl(job, "ncpus") or 1
    lines = [HEADER,
             "job id      : %s" % job.id,
             "walltime    : used %s of %s" % (wall, _rl(job, "walltime")),
             "memory      : used %s of %s" % (_ru(job, "mem"), _rl(job, "mem")),
             "cpu time    : %s on %s cores" % (cput, ncpus)]
    if wall and cput is not None and int(wall) > 0:
        eff = 100.0 * int(cput) / (int(wall) * int(ncpus))
        lines.append("cpu use     : %.0f%% of the requested cores" % eff)
    try:
        with open(path, "a") as fh:
            fh.write("\n" + "\n".join(lines) + "\n")
    except (IOError, OSError) as exc:
        pbs.logjobmsg(str(job.id), "%s: cannot write summary: %s" % (e.hook_name, exc))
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
