# cap-exported-environment-size.py - Cap the size of the environment passed to PBS jobs
#
# qsub -V copies the whole login environment, including shell functions and
# module state, into every job record. Large environments slow qstat, grow the
# datastore and can break job start on the execution host.
#
# Hook event: queuejob
# API names checked against OpenPBS commit cd7ab5edaf03.
# Not tested on a live PBS server. Test on a non-production queue first.

import pbs

# ---------------------------------------------------------------- CONFIG
# Largest total environment size accepted.
MAX_ENV_BYTES = 65536
# Largest single variable value accepted.
MAX_VALUE_BYTES = 16384
# ------------------------------------------------------------ END CONFIG


def main(e):
    env = e.job.Variable_List
    if not env:
        e.accept()
    total = 0
    biggest, biggest_len = "", 0
    for name in env.keys():
        size = len(str(name)) + len(str(env[name]))
        total += size
        if size > biggest_len:
            biggest, biggest_len = name, size
    if biggest_len > MAX_VALUE_BYTES:
        e.reject("Environment variable %s is %d bytes (limit %d). Unset it or "
                 "pass only what the job needs with qsub -v."
                 % (biggest, biggest_len, MAX_VALUE_BYTES))
    if total > MAX_ENV_BYTES:
        e.reject("Exported environment is %d bytes (limit %d); largest variable "
                 "is %s. Avoid qsub -V and pass named variables with -v."
                 % (total, MAX_ENV_BYTES, biggest))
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
