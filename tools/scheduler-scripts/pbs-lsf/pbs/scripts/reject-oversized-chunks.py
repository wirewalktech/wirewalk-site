# reject-oversized-chunks.py - Reject PBS chunks larger than any node
#
# A chunk with more ncpus or GPUs than any single node offers stays queued
# forever with a comment most users never read. Rejecting it at qsub gives an
# immediate, specific error.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Largest value of each integer resource available on one node.
NODE_MAX = {'ncpus': 128, 'ngpus': 8}
# Upper bound on the total number of chunks (the number of vnodes is a
# sensible value).
MAX_CHUNKS = 4096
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
    chunks = _chunks(job)
    if sum(n for n, _ in chunks) > MAX_CHUNKS:
        e.reject("select asks for %d chunks; the cluster has at most %d."
                 % (sum(n for n, _ in chunks), MAX_CHUNKS))
    for _, res in chunks:
        for name, most in NODE_MAX.items():
            if name in res and int(res[name]) > most:
                e.reject("a chunk asks for %s=%s but no node has more than %d. "
                         "Split the request into more chunks."
                         % (name, res[name], most))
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
