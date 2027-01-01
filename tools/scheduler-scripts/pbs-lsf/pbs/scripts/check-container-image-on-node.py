# check-container-image-on-node.py - Check the container image exists before a PBS job starts
#
# A container job whose image path has a typo, or sits on a filesystem the
# compute nodes do not mount, waits in the queue and then fails in its first
# second with an obscure runtime error. This hook checks the file first and
# explains.
#
# Hook event: execjob_begin
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Job environment variable that names the image.
IMAGE_VAR = 'CONTAINER_IMAGE'
# Smaller files are treated as truncated images.
MIN_BYTES = 1024
# ------------------------------------------------------------ END CONFIG


def main(e):
    job = e.job
    env = job.Variable_List
    if not job.in_ms_mom() or not env or IMAGE_VAR not in env:
        e.accept()
    image = str(env[IMAGE_VAR])
    if not image.startswith("/"):
        e.accept()  # pulled from a registry at run time
    reason = None
    if not os.path.isfile(image):
        reason = "does not exist on %s" % pbs.get_local_nodename()
    elif not os.access(image, os.R_OK):
        reason = "is not readable"
    elif os.path.getsize(image) < MIN_BYTES:
        reason = "is only %d bytes" % os.path.getsize(image)
    if reason is None:
        e.accept()
    pbs.logjobmsg(str(job.id), "%s: container image %s %s; deleting job"
                  % (e.hook_name, image, reason))
    job.delete()
    e.reject("container image %s %s" % (image, reason))


e = pbs.event()
try:
    main(e)
except SystemExit:
    raise
except Exception as exc:
    # A bug here must not block the event for everyone: log it and accept.
    pbs.logmsg(pbs.LOG_ERROR, "%s: unexpected error: %r" % (e.hook_name, exc))
    e.accept()
