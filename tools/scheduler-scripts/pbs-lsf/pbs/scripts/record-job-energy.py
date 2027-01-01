# record-job-energy.py - Record the CPU energy used by each PBS job
#
# Energy per job is the basis for any efficiency report or energy-aware
# charging, and on Intel and AMD nodes the CPU packages already count it. This
# hook takes the counter difference over the job's life on each node.
#
# Hook event: execjob_begin,execjob_epilogue
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import glob
import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Package energy counters (microjoules).
RAPL_GLOB = '/sys/class/powercap/intel-rapl:[0-9]*/energy_uj'
# Counter ranges, used to correct wrap-around.
RAPL_MAX_GLOB = '/sys/class/powercap/intel-rapl:[0-9]*/max_energy_range_uj'
# Where the start readings are kept.
STATE_DIR = '/var/spool/pbs/mom_priv/energy'
# Queues where the node's energy is attributed to the job in
# resources_used.energy.
SET_ENERGY_QUEUES = ['wholenode', 'mpi']
# ------------------------------------------------------------ END CONFIG


def _rapl_joules():
    """Sum of the package energy counters in joules, or None without RAPL."""
    total, found = 0.0, False
    for path in glob.glob(RAPL_GLOB):
        try:
            with open(path) as fh:
                total += int(fh.read().strip()) / 1e6
            found = True
        except (IOError, OSError, ValueError):
            pass
    return total if found else None


def main(e):
    job = e.job
    jid = str(job.id)
    state = os.path.join(STATE_DIR, jid)
    now = _rapl_joules()
    if now is None:
        e.accept()  # no RAPL on this node
    if e.type == pbs.EXECJOB_BEGIN:
        if not os.path.isdir(STATE_DIR):
            os.makedirs(STATE_DIR, 0o700)
        with open(state, "w") as fh:
            fh.write("%r\n" % now)
        e.accept()
    try:
        with open(state) as fh:
            start = float(fh.read().strip())
        os.unlink(state)
    except (IOError, OSError, ValueError):
        e.accept()
    joules = now - start
    if joules < 0:
        # one or more counters wrapped; add the total range once
        span = 0.0
        for path in glob.glob(RAPL_MAX_GLOB):
            try:
                with open(path) as fh:
                    span += int(fh.read().strip()) / 1e6
            except (IOError, OSError, ValueError):
                pass
        joules += span
    pbs.logjobmsg(jid, "%s: %.0f J CPU package energy on %s"
                  % (e.hook_name, joules, pbs.get_local_nodename()))
    queue = str(job.queue) if job.queue else ""
    if queue in SET_ENERGY_QUEUES and job.in_ms_mom():
        job.resources_used["energy"] = joules / 3.6e6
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
