# route-large-memory-jobs.py - Route high-memory PBS jobs to the himem queue
#
# High-memory nodes are few, so they should run only the jobs that cannot fit
# elsewhere. This hook routes by the largest chunk: big chunks go to himem,
# small chunks are refused there.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Usable memory of a standard node in GB.
STANDARD_NODE_GB = 256
# Queue that serves the large-memory nodes.
HIMEM_QUEUE = 'himem'
# Reject jobs in the himem queue that fit on a standard node.
BLOCK_SMALL_IN_HIMEM = True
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
    sizes = [pbs.size_to_kbytes(pbs.size(r["mem"])) / 1048576.0
             for _, r in _chunks(job) if "mem" in r]
    if not sizes and _rl(job, "mem") is not None:
        sizes = [pbs.size_to_kbytes(_rl(job, "mem")) / 1048576.0]
    biggest = max(sizes) if sizes else 0.0
    queue = _qname(job)
    if biggest > STANDARD_NODE_GB:
        if not queue:
            dest = pbs.server().queue(HIMEM_QUEUE)
            if dest is None:
                e.reject("queue '%s' does not exist." % HIMEM_QUEUE)
            job.queue = dest
        elif queue != HIMEM_QUEUE:
            e.reject("A %.0f GB chunk does not fit on nodes of queue '%s'. "
                     "Use -q %s." % (biggest, queue, HIMEM_QUEUE))
    elif queue == HIMEM_QUEUE and BLOCK_SMALL_IN_HIMEM:
        e.reject("Queue '%s' is for chunks above %d GB; this job's largest "
                 "chunk is %.0f GB." % (HIMEM_QUEUE, STANDARD_NODE_GB, biggest))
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
