# block-exclusive-placement.py - Block place=excl on shared PBS queues
#
# A two-core job with place=excl holds an entire node and the accounting only
# shows two cores. This hook keeps exclusive placement for the queues where
# whole-node use is intended.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Queues where exclusive placement is allowed.
EXCL_QUEUES = ['wholenode', 'bigmem']
# Instead of rejecting, replace excl/exclhost with shared and accept.
REWRITE = False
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
    place = _rl(job, "place")
    if place is None or _qname(job) in EXCL_QUEUES:
        e.accept()
    parts = str(place).split(":")
    if "excl" not in parts and "exclhost" not in parts:
        e.accept()
    if REWRITE:
        parts = ["shared" if p in ("excl", "exclhost") else p for p in parts]
        job.Resource_List["place"] = pbs.place(":".join(parts))
        e.accept()
    e.reject("place=%s is only allowed in queue(s): %s"
             % (place, ", ".join(EXCL_QUEUES)))


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
