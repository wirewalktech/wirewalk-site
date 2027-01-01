# validate-container-image.py - Restrict PBS container jobs to approved registries
#
# Container jobs that pull arbitrary images from the internet, or pass options
# such as --privileged, bypass the controls on the rest of the software stack.
# This hook accepts only images from registries and paths you list.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Job environment variable that names the image (qsub -v CONTAINER_IMAGE=...).
IMAGE_VAR = 'CONTAINER_IMAGE'
# Job environment variable with extra runtime options.
OPTIONS_VAR = 'CONTAINER_OPTS'
# Accepted registry prefixes.
ALLOWED_REGISTRIES = ['registry.example.org/', 'docker://registry.example.org/']
# Accepted directories for image files.
ALLOWED_PATH_PREFIXES = ['/apps/containers/', '/project/']
# Runtime options users may not pass.
BLOCKED_OPTIONS = ['--privileged',
 '--cap-add',
 '--device',
 '--pid=host',
 '--net=host',
 '--fakeroot']
# ------------------------------------------------------------ END CONFIG


def main(e):
    env = e.job.Variable_List
    if not env or IMAGE_VAR not in env or not str(env[IMAGE_VAR]):
        e.accept()  # not a container job
    image = str(env[IMAGE_VAR])
    if image.startswith("/"):
        ok = ".." not in image.split("/") and \
            any(image.startswith(p) for p in ALLOWED_PATH_PREFIXES)
    else:
        ok = any(image.startswith(r) for r in ALLOWED_REGISTRIES)
    if not ok:
        e.reject("Container image '%s' is not from an approved location. "
                 "Allowed: %s" % (image, ", ".join(ALLOWED_REGISTRIES +
                                                    ALLOWED_PATH_PREFIXES)))
    opts = str(env[OPTIONS_VAR]) if OPTIONS_VAR in env else ""
    for word in opts.split():
        for blocked in BLOCKED_OPTIONS:
            if word == blocked or word.startswith(blocked + "=") or \
                    word.startswith(blocked):
                e.reject("Container option '%s' is not allowed." % word)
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
