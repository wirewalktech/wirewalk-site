# default-project-from-group.py - Set the PBS project from the user's Unix group
#
# Jobs submitted without -P carry the placeholder project and fall out of
# usage reports. This hook assigns a project from the submitter's primary
# group.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import grp
import pwd
import pbs

# ---------------------------------------------------------------- CONFIG
# Map of Unix group to project name.
GROUP_TO_PROJECT = {'chem': 'proj123', 'physics': 'proj456'}
# For groups not in the map, use the group name as the project.
USE_GROUP_NAME = True
# Value PBS stores when no project is given.
PLACEHOLDER = '_pbs_project_default'
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    current = str(job.project) if job.project else ""
    if current and current != PLACEHOLDER:
        e.accept()
    try:
        group = grp.getgrgid(pwd.getpwnam(e.requestor).pw_gid).gr_name
    except KeyError:
        e.accept()
    project = GROUP_TO_PROJECT.get(group, group if USE_GROUP_NAME else None)
    if project:
        job.project = project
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
