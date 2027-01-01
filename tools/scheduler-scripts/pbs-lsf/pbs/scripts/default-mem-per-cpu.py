# default-mem-per-cpu.py - Fill in PBS memory from cores when none is requested
#
# Users who only think in cores submit chunks with no memory, and the
# scheduler then packs them as if they use none. This hook gives each such
# chunk a proportional share of node memory.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Memory to assign per requested core, in MB. Use node memory divided by node
# cores, minus headroom.
MB_PER_CPU = 3800
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def main(e):
    job = e.job
    sel = _rl(job, "select")
    if sel is None:
        if _rl(job, "mem") is None and _rl(job, "ncpus") is not None:
            job.Resource_List["mem"] = pbs.size("%dmb" % (int(_rl(job, "ncpus")) * MB_PER_CPU))
        e.accept()
    out, changed = [], False
    for part in str(sel).split("+"):
        fields = part.split(":")
        names = [f.split("=", 1)[0] for f in fields if "=" in f]
        if "mem" not in names:
            ncpus = 1
            for f in fields:
                if f.startswith("ncpus="):
                    ncpus = int(f.split("=", 1)[1])
            if fields == [part] and part.isdigit():
                fields.append("ncpus=1")
            fields.append("mem=%dmb" % (ncpus * MB_PER_CPU))
            changed = True
        out.append(":".join(fields))
    if changed:
        job.Resource_List["select"] = pbs.select("+".join(out))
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
