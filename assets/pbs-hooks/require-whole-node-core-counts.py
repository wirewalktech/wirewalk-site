# require-whole-node-core-counts.py - Require whole-node core counts in a PBS queue
#
# In a queue that hands out whole nodes, a chunk of 3 cores still occupies all
# of them but is charged for 3. This hook makes every chunk ask for the full
# node so the request and the charge agree.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues that allocate whole nodes.
WHOLE_NODE_QUEUES = ['wholenode']
# Core counts of the node types in those queues.
NODE_CORE_COUNTS = [64, 128]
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
    if _qname(job) not in WHOLE_NODE_QUEUES:
        e.accept()
    chunks = _chunks(job)
    if not chunks:
        e.reject("queue '%s' needs a select request of whole nodes, for example "
                 "-l select=2:ncpus=%d" % (_qname(job), NODE_CORE_COUNTS[0]))
    for _, res in chunks:
        if int(res.get("ncpus", 1)) not in NODE_CORE_COUNTS:
            e.reject("queue '%s' allocates whole nodes: ncpus per chunk must be "
                     "one of %s, got %s." % (_qname(job), NODE_CORE_COUNTS,
                                             res.get("ncpus", 1)))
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
