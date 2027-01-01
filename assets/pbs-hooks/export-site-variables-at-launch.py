# export-site-variables-at-launch.py - Export site variables into every PBS job
#
# Site paths and cluster names change over time and user scripts hard-code
# them. This hook injects a small set of variables at launch so scripts can
# refer to them by name.
#
# Hook event: execjob_launch
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Variables to export. Placeholders: {user}, {jobid}, {host}.
SITE_VARS = {'SITE_CLUSTER': 'cluster1',
 'SITE_SCRATCH': '/scratch/{user}',
 'SITE_JOB_HOST': '{host}'}
# Overwrite values the job already has.
OVERRIDE = False
# ------------------------------------------------------------ END CONFIG


def _owner(job):
    # Job_Owner is user@submit_host; euser is the account the job runs as.
    if job.euser:
        return str(job.euser)
    return str(job.Job_Owner or "").split("@")[0]


def main(e):
    job = e.job
    ctx = {"user": _owner(job), "jobid": str(job.id),
           "host": pbs.get_local_nodename()}
    for name, template in SITE_VARS.items():
        if name.startswith("PBS_"):
            continue
        if OVERRIDE or name not in e.env:
            e.env[name] = template.format(**ctx)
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
