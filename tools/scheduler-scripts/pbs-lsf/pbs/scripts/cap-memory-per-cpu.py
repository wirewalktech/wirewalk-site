# cap-memory-per-cpu.py - Cap memory per CPU in PBS job requests
#
# A chunk that asks for 1 core and most of a node's memory blocks the other
# cores on that node, and one that asks for more memory than any node has
# never runs. This hook catches both at submission.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Highest memory per core allowed outside the exempt queues, in GB.
MAX_GB_PER_CPU = 8.0
# Memory of the largest node: no single chunk may ask for more.
MAX_CHUNK_MEM_GB = 1024
# Queues where the per-core ratio is not enforced.
HIMEM_QUEUES = ['himem']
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
    queue = _qname(job)
    for count, res in _chunks(job):
        if "mem" not in res:
            continue
        gb = pbs.size_to_kbytes(pbs.size(res["mem"])) / 1048576.0
        ncpus = int(res.get("ncpus", 1)) or 1
        if gb > MAX_CHUNK_MEM_GB:
            e.reject("chunk mem=%s is larger than the biggest node (%d GB); this "
                     "job could never run." % (res["mem"], MAX_CHUNK_MEM_GB))
        if queue not in HIMEM_QUEUES and gb / ncpus > MAX_GB_PER_CPU:
            e.reject("chunk asks for %.1f GB per core; the limit is %.1f GB. "
                     "Request more ncpus or submit to queue %s."
                     % (gb / ncpus, MAX_GB_PER_CPU,
                        HIMEM_QUEUES[0] if HIMEM_QUEUES else "a high-memory queue"))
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
