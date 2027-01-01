---
layout: script
title: "Cap the size of the environment passed to PBS jobs"
seo_title: "Cap the size of the environment passed to PBS jobs"
description: "PBS queuejob hook that rejects jobs whose exported environment (qsub -V or -v) is larger than a byte limit, which otherwise bloats the server database."
summary: "qsub -V copies the whole login environment, including shell functions and module state, into every job record. Large environments slow qstat, grow the datastore and can break job start on the execution host."
lib: pbs-hooks
lib_title: "PBS hook scripts"
category: submission-validation
category_title: "Submission validation"
kind_label: "PBS queuejob hook"
code_language: python
filename: "cap-exported-environment-size.py"
download: /assets/pbs-hooks/cap-exported-environment-size.py
verified: "OpenPBS source commit cd7ab5edaf03"
scheduler: PBS
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["pbs qsub -V problems", "pbs variable_list too large", "pbs environment size limit", "pbs job env bloat"]
related:
  - { slug: reject-dangerous-env-vars, title: "Reject PBS jobs that export LD_PRELOAD and similar" }
  - { slug: set-omp-threads-at-launch, title: "Set OMP_NUM_THREADS from the PBS allocation" }
  - { slug: log-submissions-as-json, title: "Log every PBS job submission as a JSON line" }
  - { slug: restrict-qalter-walltime-increase, title: "Stop users extending PBS walltime with qalter" }
  - { slug: recheck-limits-on-qmove, title: "Re-check walltime and size limits on PBS qmove" }
---
{% raw %}
## What it does

- Adds up the length of every name and value in the job's Variable_List.
- Rejects if the total is above MAX_ENV_BYTES or any single value is above MAX_VALUE_BYTES.
- The message names the largest variable so the user knows what to unset.

## The script

[Download cap-exported-environment-size.py](/assets/pbs-hooks/cap-exported-environment-size.py){: .download-link} 51 lines, Python 3.

```python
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
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_ENV_BYTES` | `65536` | Largest total environment size accepted. |
| `MAX_VALUE_BYTES` | `16384` | Largest single variable value accepted. |

## Install

```
qmgr -c "create hook cap_exported_environment_size"
qmgr -c "set hook cap_exported_environment_size event = queuejob"
qmgr -c "import hook cap_exported_environment_size application/x-python default cap-exported-environment-size.py"
qmgr -c "set hook cap_exported_environment_size enabled = true"
```

## How it was checked

Not run on a live PBS server. python3 -m py_compile, static check that every pbs.* name, job, vnode, queue and reservation attribute and built-in resource used exists in OpenPBS commit cd7ab5edaf03, and 3 cases against a mock pbs module that enforces the per-event rules.

{% endraw %}
