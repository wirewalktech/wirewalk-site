# cap-array-size.py - Cap the size of PBS job arrays
#
# The server-wide max_array_size applies to every queue alike and reports a
# bare error. This hook gives per-queue limits and tells the user how many
# subjobs they asked for.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import re
import pbs

# ---------------------------------------------------------------- CONFIG
# Largest array per queue.
MAX_SUBJOBS = {'debug': 10, 'gpu': 500}
# Limit for queues not listed.
DEFAULT_MAX_SUBJOBS = 5000
# ------------------------------------------------------------ END CONFIG


def _qname(job):
    # In a queuejob hook job.queue is empty when the user gave no -q.
    return str(job.queue) if job.queue else ""


def main(e):
    job = e.job
    spec = job.array_indices_submitted
    if not spec:
        e.accept()
    m = re.match(r"^(\d+)-(\d+)(?::(\d+))?", str(spec))
    if not m:
        e.accept()  # single index or a form PBS itself will validate
    start, end, step = int(m.group(1)), int(m.group(2)), int(m.group(3) or 1)
    count = (end - start) // max(step, 1) + 1
    queue = _qname(job)
    limit = MAX_SUBJOBS.get(queue, DEFAULT_MAX_SUBJOBS)
    if count > limit:
        e.reject("array has %d subjobs; queue '%s' allows %d. Split the array "
                 "or pack several tasks into each subjob."
                 % (count, queue or "default", limit))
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
