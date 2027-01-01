# require-project.py - Require a project on every PBS job
#
# PBS assigns a placeholder project when the user gives none, so fairshare and
# reports lump that work together. This hook requires a real project and can
# restrict it to a known list.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Allowed project names. Leave empty to accept any non-placeholder value.
KNOWN_PROJECTS = []
# Value PBS stores when no project is given.
PLACEHOLDER = '_pbs_project_default'
# Users that do not need a project.
EXEMPT_USERS = ['root']
# ------------------------------------------------------------ END CONFIG


def main(e):
    if e.requestor in EXEMPT_USERS:
        e.accept()
    project = str(e.job.project) if e.job.project else ""
    if not project or project == PLACEHOLDER:
        e.reject("No project given. Submit with: qsub -P <project> ...")
    if KNOWN_PROJECTS and project not in KNOWN_PROJECTS:
        e.reject("Unknown project '%s'." % project)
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
