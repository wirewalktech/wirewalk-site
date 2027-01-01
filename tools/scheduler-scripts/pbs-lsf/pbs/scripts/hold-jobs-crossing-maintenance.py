# hold-jobs-crossing-maintenance.py - Keep PBS jobs from running into a maintenance window
#
# Jobs that are still running when maintenance starts have to be killed. This
# hook checks each job start against a file of planned windows and makes jobs
# that would not finish in time wait until afterwards.
#
# Hook event: runjob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import time
import pbs

# ---------------------------------------------------------------- CONFIG
# Lines of 'start_epoch end_epoch [comment]'. Generate with date +%s.
WINDOWS_FILE = '/var/spool/pbs/site/maintenance_windows'
# Walltime assumed for jobs that have none.
ASSUMED_WALLTIME = '24:00:00'
# Queues allowed to run during maintenance.
EXEMPT_QUEUES = ['maint']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _windows():
    out = []
    try:
        with open(WINDOWS_FILE) as fh:
            for line in fh:
                parts = line.split("#", 1)[0].split()
                if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                    out.append((int(parts[0]), int(parts[1])))
    except (IOError, OSError):
        pass
    return out


def main(e):
    job = e.job
    queue = str(job.queue) if job.queue else ""
    if queue in EXEMPT_QUEUES:
        e.accept()
    now = time.time()
    wt = _rl(job, "walltime")
    end = now + int(wt if wt is not None else pbs.duration(ASSUMED_WALLTIME))
    for start, stop in _windows():
        if now < stop and end > start:
            job.Execution_Time = stop
            e.reject("job would run into maintenance starting %s; deferred "
                     "until it ends" % time.strftime("%Y-%m-%d %H:%M",
                                                     time.localtime(start)))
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
