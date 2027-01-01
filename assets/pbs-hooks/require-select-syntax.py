# require-select-syntax.py - Reject old nodes= and ncpus= PBS requests
#
# Old-style requests are converted by the server with rules most users do not
# know, and the result often differs from what they meant. Requiring select
# makes the request explicit and lets other hooks inspect it reliably.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Also reject bare -l ncpus= and -l mem= requests.
REQUIRE_SELECT = True
# Accept jobs that request no ncpus, mem or nodes at all (they get the
# defaults).
ALLOW_EMPTY = True
# ------------------------------------------------------------ END CONFIG


def _rl(job, name):
    # Resource_List[name] raises for a resource this server does not define.
    try:
        return job.Resource_List[name]
    except Exception:
        return None


def main(e):
    job = e.job
    hint = "Use: qsub -l select=<chunks>:ncpus=<n>:mem=<size> -l place=<pack|scatter>"
    if _rl(job, "nodes") is not None:
        e.reject("-l nodes= is not accepted here. " + hint)
    if _rl(job, "select") is not None:
        e.accept()
    bare = _rl(job, "ncpus") is not None or _rl(job, "mem") is not None
    if bare and REQUIRE_SELECT:
        e.reject("-l ncpus= and -l mem= without select are not accepted here. " + hint)
    if not bare and not ALLOW_EMPTY:
        e.reject("No resources requested. " + hint)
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
