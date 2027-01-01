# cap-interactive-walltime.py - Cap and default the walltime of interactive PBS jobs
#
# Interactive sessions are often left open and idle, holding cores or GPUs for
# days. This hook bounds how long an interactive session can ask for and fills
# in a short default.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Walltime for interactive jobs that request none.
DEFAULT_WALLTIME = '01:00:00'
# Longest interactive session.
MAX_WALLTIME = '08:00:00'
# Longest interactive session that holds GPUs.
MAX_GPU_WALLTIME = '04:00:00'
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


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
    if not job.interactive:
        e.accept()
    wt = _rl(job, "walltime")
    if wt is None:
        job.Resource_List["walltime"] = pbs.duration(DEFAULT_WALLTIME)
        e.accept()
    gpu = _total(job, "ngpus") > 0
    limit = pbs.duration(MAX_GPU_WALLTIME if gpu else MAX_WALLTIME)
    if int(wt) > int(limit):
        e.reject("Interactive %ssessions are limited to %s; submit longer work "
                 "as a batch job." % ("GPU " if gpu else "", limit))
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
