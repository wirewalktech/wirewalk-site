# enforce-cpus-per-gpu.py - Enforce a CPU-to-GPU ratio in PBS GPU requests
#
# A chunk that takes one GPU and most of a node's cores leaves the node's
# other GPUs with no cores to serve them. This hook keeps core requests in
# proportion to GPU requests.
#
# Hook event: queuejob
# Needs site-defined custom resource(s): ngpus
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Most cores per GPU in a chunk (node cores divided by node GPUs).
MAX_CPUS_PER_GPU = 16
# Fewest cores per GPU in a chunk.
MIN_CPUS_PER_GPU = 1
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
    for _, res in _chunks(e.job):
        gpus = int(res.get("ngpus", 0))
        if gpus <= 0:
            continue
        ncpus = int(res.get("ncpus", 1))
        ratio = ncpus / float(gpus)
        if ratio > MAX_CPUS_PER_GPU:
            e.reject("chunk asks for %d cores with %d GPU(s); at most %d cores "
                     "per GPU are allowed." % (ncpus, gpus, MAX_CPUS_PER_GPU))
        if ratio < MIN_CPUS_PER_GPU:
            e.reject("chunk asks for %d cores with %d GPU(s); request at least "
                     "%d core(s) per GPU." % (ncpus, gpus, MIN_CPUS_PER_GPU))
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
