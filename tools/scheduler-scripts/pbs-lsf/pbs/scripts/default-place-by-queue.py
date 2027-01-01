# default-place-by-queue.py - Set a default PBS place spec per queue
#
# The server-wide default placement suits either packed serial work or
# scattered MPI work, not both. This hook lets each queue have its own default
# while leaving explicit requests alone.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Default place value per queue.
PLACE_BY_QUEUE = {'mpi': 'scatter:excl',
 'serial': 'pack:shared',
 'wholenode': 'scatter:exclhost'}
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


def main(e):
    job = e.job
    if _rl(job, "place") is not None:
        e.accept()
    value = PLACE_BY_QUEUE.get(_qname(job))
    if value:
        job.Resource_List["place"] = pbs.place(value)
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
