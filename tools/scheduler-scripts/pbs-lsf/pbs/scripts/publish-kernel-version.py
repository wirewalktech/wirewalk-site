# publish-kernel-version.py - Publish each PBS node's kernel version as a resource
#
# During a rolling kernel or driver update some nodes run the old image and
# some the new. A resource carrying the kernel release lets you list who is on
# what and lets a job select the version it was built for.
#
# Hook event: exechost_startup
# Needs site-defined custom resource(s): kernel_version
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import os
import pbs

# ---------------------------------------------------------------- CONFIG
# Drop the trailing architecture, for example .x86_64, from the value.
STRIP_ARCH = True
# ------------------------------------------------------------ END CONFIG


def main(e):
    me = pbs.get_local_nodename()
    if me not in e.vnode_list:
        e.accept()
    release = os.uname().release
    if STRIP_ARCH:
        for arch in (".x86_64", ".aarch64", ".ppc64le"):
            if release.endswith(arch):
                release = release[:-len(arch)]
    e.vnode_list[me].resources_available["kernel_version"] = release
    pbs.logmsg(pbs.LOG_DEBUG, "%s: %s kernel %s" % (e.hook_name, me, release))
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
