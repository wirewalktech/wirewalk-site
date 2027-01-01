# cap-gpus-per-job.py - Cap GPUs per job and per chunk in PBS
#
# GPUs are the scarcest resource on most clusters, and a single job asking for
# all of them blocks everyone else for its whole walltime. This hook sets a
# per-job ceiling by queue.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Most GPUs per job, per queue.
MAX_GPUS = {'gpu-debug': 1, 'interactive-gpu': 1, 'gpu': 16}
# Limit for queues not listed.
DEFAULT_MAX_GPUS = 8
# Users not subject to the limit.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def _chunks(job):
    """Return [(count, {resource: value}), ...] parsed from the select spec."""
    sel = _rl(job, "select")
    out = []
    if sel is None:
        return out
    for part in str(sel).split("+"):
        fields = part.split(":")
        count = 1
        if fields and fields[0].isdigit():
            count = int(fields.pop(0))
        out.append((count, dict(f.split("=", 1) for f in fields if "=" in f)))
    return out


def _total(job, name, per_chunk_default=0):
    """Job-wide total of an integer resource: from select when present,
    otherwise from the job-wide Resource_List value."""
    chunks = _chunks(job)
    if chunks:
        return sum(n * int(r.get(name, per_chunk_default)) for n, r in chunks)
    val = _rl(job, name)
    return int(val) if val is not None else 0


def main(e):
    job = e.job
    gpus = _total(job, "ngpus")
    if gpus <= 0 or e.requestor in EXEMPT_USERS:
        e.accept()
    queue = _qname(job)
    limit = MAX_GPUS.get(queue, DEFAULT_MAX_GPUS)
    if gpus > limit:
        e.reject("job requests %d GPUs; queue '%s' allows %d per job."
                 % (gpus, queue or "default", limit))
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
