# tolerate-node-failures-for-large-jobs.py - Let large PBS jobs tolerate node failures at start
#
# The more nodes a job spans, the more likely one of them fails its prologue
# or join and sends the whole job back to the queue. Marking big jobs as
# failure-tolerant at start lets PBS continue with healthy nodes when paired
# with a node-release hook.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Chunk count at which the attribute is set.
MIN_CHUNKS = 64
# Value to set: job_start or all.
VALUE = 'job_start'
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


def main(e):
    job = e.job
    if job.tolerate_node_failures:
        e.accept()
    if sum(n for n, _ in _chunks(job)) >= MIN_CHUNKS:
        job.tolerate_node_failures = VALUE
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
