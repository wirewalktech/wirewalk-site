# route-gpu-jobs-to-gpu-queue.py - Route PBS jobs that request GPUs to the GPU queue
#
# Users forget -q gpu, and a GPU request in a CPU queue either never runs or
# runs with the wrong limits. This hook puts GPU work where it belongs at
# submission.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queue that serves GPU nodes.
GPU_QUEUE = 'gpu'
# Other queues where GPU requests are valid.
OTHER_GPU_QUEUES = ['gpu-debug', 'interactive-gpu']
# Move jobs that named a non-GPU queue instead of rejecting them.
MOVE_EXPLICIT = False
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
    if _total(job, "ngpus") <= 0:
        e.accept()
    queue = _qname(job)
    if queue == GPU_QUEUE or queue in OTHER_GPU_QUEUES:
        e.accept()
    if queue and not MOVE_EXPLICIT:
        e.reject("This job requests GPUs but queue '%s' has none. Use -q %s."
                 % (queue, GPU_QUEUE))
    target = pbs.server().queue(GPU_QUEUE)
    if target is None:
        e.reject("GPU queue '%s' does not exist; contact the administrators."
                 % GPU_QUEUE)
    job.queue = target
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
