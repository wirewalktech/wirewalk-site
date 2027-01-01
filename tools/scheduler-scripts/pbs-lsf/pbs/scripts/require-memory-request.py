# require-memory-request.py - Require a memory request on every PBS job
#
# A job with no memory request is scheduled as if it needs none, so several
# can land on one node and push it into swap or the OOM killer. This hook
# makes the request mandatory.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues where a missing memory request is allowed.
EXEMPT_QUEUES = []
# If True, every chunk of a multi-chunk select must carry its own mem value.
REQUIRE_IN_EVERY_CHUNK = True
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


def main(e):
    job = e.job
    if _qname(job) in EXEMPT_QUEUES:
        e.accept()
    chunks = _chunks(job)
    if chunks:
        have = ["mem" in r for _, r in chunks]
        ok = all(have) if REQUIRE_IN_EVERY_CHUNK else any(have)
    else:
        ok = _rl(job, "mem") is not None
    if not ok:
        e.reject("No memory requested. Add mem to each chunk, for example: "
                 "qsub -l select=1:ncpus=4:mem=16gb ...")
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
