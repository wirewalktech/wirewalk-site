---
layout: post
title: Qualify Linux worker completion identity in HPC result collectors
seo_title: 'HPC Local Worker Supervision: pidfd Poll and Exit-Status Admission'
description: Use a stable Linux process descriptor for directly spawned worker completion
  and separate readiness from a successful HPC result.
summary: A native Linux fixture waits on process descriptors for two controlled children
  and proves identical readiness can accompany successful or failed exit status.
date: "2027-01-02T01:31:56-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-worker-pidfd-completion-qualification/
tags:
- HPC
- Linux
- Process supervision
- pidfd
- Scheduling
- Reliability
content_type: Technical guide
domain: HPC scheduling and resource management
reference_topics:
- schedulers
- os-kernel
- reliability
- observability
---

A node-local HPC orchestration worker might launch an application-specific conversion, shard validation or preprocessing process before releasing a generation to the next task. If the collector equates disappearance of a numeric PID with successful completion, it can admit a failed result or accidentally associate a later process using the same number with an older task. Numeric process IDs have a lifecycle and are reused; the intended result generation needs a separate identity and a completion contract.

This article is scoped to local children started by the collector itself inside an already approved job allocation. It does not replace Slurm process tracking, cgroup containment, MPI fault handling, or scheduler accounting on other machines. The [Linux man-pages 6.20 pidfd_open(2) manual](https://man7.org/linux/man-pages/man2/pidfd_open.2.html) specifies an interface introduced in Linux 5.3 for obtaining a file descriptor that refers to a process. The descriptor can be monitored with poll, select or epoll; the manual describes poll readability as the process reaching termination, with hangup after reaping. A readiness indication is not an application exit code, stderr record or accepted scientific answer. [poll(2)](https://man7.org/linux/man-pages/man2/poll.2.html) specifies its readiness reporting model. Python 3.12 [os.pidfd_open](https://docs.python.org/3.12/library/os.html#os.pidfd_open) and [Popen.wait](https://docs.python.org/3.12/library/subprocess.html#subprocess.Popen.wait) provide the relevant local interfaces.

A pidfd is valuable only when it was obtained for the intended process. Opening one from a numeric PID observed earlier in a file does not magically resolve an already stale identity. In a directly spawned child workflow, the Linux manual discusses obtaining a descriptor after fork even if the child has exited, provided the child has not already been automatically or independently reaped and the relevant SIGCHLD conditions hold. If an asynchronous collector can reap the child first, a design may need a process-creation API that returns the descriptor at creation, where supported, rather than hoping numeric PID lookup remains safe. Confirm the actual supervision library and ownership of child reaping; this guide uses ordinary Popen children whose supervisor keeps them alive with an explicit one-byte handoff.

## Model the job result lifecycle

Separate the run generation identity from scheduler identifiers and process IDs. A workflow orchestration record can supply a unique generation, expected application stage, approved executable and version, configuration/content digest, required artifacts, expected successful exit policy and a release state. Then local worker supervision can attach to the process it starts. Do not use the local PID as a globally unique job or workstation identity.

| Stage | Required evidence | Interpretation |
| --- | --- | --- |
| Child launched | Expected local executable and this run generation's launch record | A worker exists; no results are accepted |
| Child descriptor retained | Descriptor acquired for this controlled unreaped child | Lifecycle observation attached to the intended local child |
| Descriptor becomes readable | Event observed by supervisor | Process termination indication, not success |
| Child reaped | Wait status or exit code from the same child | Can reject unsuccessful execution; success remains a candidate |
| Artifact verified | Expected schema, identity, checksums and scientific invariant | Candidate may pass the result gate |
| Scheduler reconciled | Approved allocation/step record and expected generation | End-to-end provenance; do not infer scheduler completion from the local descriptor |

Design the artifact path and temporary output cleanup so that a failed worker cannot leave a result indistinguishable from a previous success. A successful exit code is also not enough on its own; the output may be absent, stale, incomplete or contain validly formatted but wrong scientific state. The supervisor should publish the candidate only after validated result identity and content checks, and it should preserve the worker's actual exit information and diagnostic context on failure. A child descriptor does not represent its descendants or an entire MPI or multi-process job. Track the appropriate process tree through the documented scheduler model, without trying to override it using local process controls.

Long-running collectors must treat descriptors as finite resources. Register the events for the intended outstanding processes, unregister when done and close the descriptors on all completion and timeout paths. If a collector must support many simultaneously running tasks, bound the number of workers and confirm descriptor budget under its actual job limits. Timing and reaping must have one owner; a busy poll loop, two independent waiters for the same child, or reuse of a stale worker record can still damage the collector.

## Execute a local native lifecycle fixture

The fixture spawns exactly two short Python child processes in succession. Each waits for one byte on stdin, then exits with a known code. The parent obtains the pidfd before releasing that byte, tests that no termination event is present while the child is waiting, releases it, waits at most five seconds for descriptor readability, and reaps the precise child through its Popen object. The two cases intentionally have different exit statuses. Identical lifecycle readiness must not mean identical result eligibility.

Use Linux with the pidfd API permitted in the current execution environment and Python 3.12. The script monitors and, only in its cleanup path if still alive, terminates its own direct test child. It does not enumerate or signal other host processes, use an existing PID or touch a scheduler. It uses no accelerator and writes no artifacts. The script does not simulate a PID reuse event; it establishes the local distinction between lifecycle notification and actual child outcome. Save as pidfd.py. This exact fixture executed on Linux 6.18.64 with Python 3.12.16.

```python
import os, select, subprocess, sys

def observe(code):
    with subprocess.Popen([sys.executable, "-c",
                           "import sys; sys.stdin.buffer.read(1); "
                           "sys.exit(int(sys.argv[1]))", str(code)],
                          stdin=subprocess.PIPE) as child:
        try:
            fd = os.pidfd_open(child.pid, 0)
            try:
                p = select.poll()
                p.register(fd, select.POLLIN)
                assert p.poll(0) == []
                child.stdin.write(b"x")
                child.stdin.flush()
                events = p.poll(5000)
                assert any(k == fd and e & select.POLLIN
                           for k, e in events)
                actual = child.wait(timeout=5)
                assert actual == code
                print(f"pidfd ready; exit status={actual}; "
                      f"eligible={'yes' if actual==0 else 'no'}")
            finally:
                os.close(fd)
        finally:
            if child.poll() is None:
                child.kill()       # only this directly spawned test child
                child.wait(timeout=5)

observe(0)
observe(7)
```

```console
$ python --version
Python 3.12.16
$ PYTHONDONTWRITEBYTECODE=1 python pidfd.py
pidfd ready; exit status=0; eligible=yes
pidfd ready; exit status=7; eligible=no
```

The descriptor was readable for both workers, including the intentionally nonzero exit. In this limited model the zero-exit case is labeled eligible only for subsequent artifact checks, not accepted research output. No other process identity or job completion was established. The first readiness check also demonstrates that waiting for permission to start does not make the descriptor report a terminated process. The event and wait outcomes do not measure launch latency, scheduler behavior or the handling of remote faults. Applications can define explicitly permitted nonzero statuses, but such a policy must preserve the actual exit status and relate it to documented application outcome; do not broadly accept nonzero exits to hide failure.

## Validate under the intended allocation context

Proposed preflight, not run on a target cluster:

```sh
uname -r
python --version
python -c 'import os; print("pidfd API present:", hasattr(os,"pidfd_open"))'
ulimit -n
```

The presence of an API on the interpreter is not confirmation of syscall availability. A container policy, kernel version or resource ceiling may block the operation; only a bounded native test of the intended execution context verifies this interface. Compare installation provenance and image version; do not relax syscall filters, alter process containment or raise global file limits just to make a test pass. Run the fixture in a private approved allocation with the intended launcher user's permissions, not as root on a control node. If pidfd is unavailable, determine whether the existing supported child supervisor already supplies equivalent stable wait identity; do not fall back to polling arbitrary numeric PIDs recovered from prior run logs.

A deployment qualification can add small controlled children that emit a complete synthetic artifact, exit nonzero after writing partial data, exit zero without the expected artifact, or outlast a bounded test deadline. Keep each artifact in a distinct temporary run directory and verify its generation ID, expected length/digest and application known answer. Only explicitly approved temporary test children should participate. Test the result collector's own restart reconciliation using synthetic worker records; no action should be taken against recovered process IDs until identity and ownership have been established by the documented orchestration protocol. Do not interrupt real scheduler processes, suspend a running solver or force a Slurm requeue solely to exercise a toy process monitor.

Record exactly which native tests were run: worker launch method, expected and actual termination state, descriptor events, actual child exit status, artifact result and eventual release decision. A no-event timeout is not a reason to mark an absent artifact successful; distinguish unresolved lifecycle state from a rejected or correctly timed-out result. If the actual application launches MPI ranks or external helpers, qualify the job-step and rank completion contract separately, with a designated allocation and scheduler-supported observer. If the collector's worker is itself a launcher, its exit status may still fail to establish that all descendants and application outputs satisfy the project requirement.

For results associated with a scheduler job, include cluster identity and the relevant accounting row/generation. [Slurm accounting identity qualification](/writing/slurm-accounting-job-identity-epoch-qualification/) explains why numeric job IDs can also be ambiguous across time or clusters. [Slurm job-failure diagnosis](/writing/slurm-job-failure-memory-exit-code-debugging/) provides further context for step and job states. This guide complements them with the narrower native local-child readiness versus result-success distinction.

A release is held if the collector credits a failed child, accepts missing bytes or wrong generation, leaks process descriptors, cannot reconcile an unresolved run or escapes the scheduler's documented ownership boundary. Roll back the collector change to the known supported supervision implementation in the test environment, keep existing accepted generations and accounting records unchanged, and remove only test artifacts. A stable process reference helps protect one part of the orchestration contract; it cannot take the place of validated scientific work.

Related engineering method: [Qualify eventfd wakeups against HPC completion generations](/writing/hpc-eventfd-completion-generation-qualification/).
