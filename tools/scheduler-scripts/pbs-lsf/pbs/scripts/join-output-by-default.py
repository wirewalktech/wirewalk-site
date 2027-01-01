# join-output-by-default.py - Join PBS stdout and stderr by default
#
# By default every job writes separate .o and .e files, which doubles file
# counts on shared filesystems and splits error messages from their context.
# This hook merges them unless the user chose otherwise.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Value for Join_Path: oe merges stderr into stdout, eo the reverse.
JOIN_VALUE = 'oe'
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    if job.interactive or job.Join_Path or job.Error_Path:
        e.accept()
    job.Join_Path = JOIN_VALUE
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
