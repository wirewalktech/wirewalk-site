---
layout: resource
title: "Slurm tools: explain, replay and what-if"
seo_title: "Open Slurm Tools: Pending-Job Explain, Queue What-If, Preemption"
description: "Open tools for Slurm that explain why a job is waiting, replay cluster state, test a drain against the live queue, and add checkpoint-aware preemption, storage back-pressure and node trust scoring."
summary: "Open tools that make a Slurm cluster explain itself: why a job is waiting, what a drain will do to the queue, and what the cluster looked like at 2 a.m. Plus five scheduling policies Slurm does not ship with."
parent_url: /lab/
parent_title: Lab
nav_section: lab
eyebrow: Open tools
permalink: /lab/slurm-tools/
---

Slurm will tell you a job is pending for `Priority`. It will not tell you which job is holding the nodes, when it lets go, or what happens to forty other people's work if you drain a rack on Saturday morning. I wrote these tools to answer those questions from the command line, using state the controller already publishes.

The code, tests and full reference are in the [wirewalk-research repository](https://github.com/wirewalktech/wirewalk-research/tree/main/slurm-tools). Usage instructions are at [research.wirewalk.com/tools/slurm](https://research.wirewalk.com/tools/slurm/).

## What is in it

| Tool | Question it answers |
|---|---|
| `wwslurm explain` | Why is this job waiting, who holds the nodes, and how much of the wait is other jobs ahead of it? |
| `wwslurm whatif` | If I drain these nodes, add those, or submit this job, which pending jobs move and by how much? |
| `wwslurm record` and `replay` | What did the queue and the nodes look like at a past moment, and what changed since? |
| `preempt/lostwork` | Which preemption victim loses the least work? |
| `wwslurm gov` | Should I/O-heavy or power-hungry jobs start right now? |
| `wwslurm trust` | Which nodes have earned a week-long job, and which should soak-test first? |
| `wwslurm fp` | Has this script run before, what did it use, and how did it fail? |
| `wwslurm tide` | On Slinky, can idle Slurm GPU nodes serve inference until the queue needs them? |

## One pending job, explained

```console
$ wwslurm explain 4
Job 4 (ablation) by root: PENDING, asks for 1 node(s), 1 CPU(s), 4 GPU(s), limit 2h00m, partition gpu.
Waiting 8s. Slurm reason: Priority. Higher-priority jobs are ahead of this one.
Partition gpu has 4 node(s). 3 can run this job (0 have room right now, 3 are busy).
  1 out of service, IDLE+DRAIN (Xid 79 on GPU 2): gpu04
Planned start: 2026-12-22 11:48:44 (in 1h29m) on gpu03.
  It starts when job 2 (root, running, reaches its limit 2026-12-22 11:48:44) releases gpu03.
Priority is not the cause: even first in line it would wait for those resources.
```

The last line is the one a reason code cannot give you. Slurm says `Priority`; the plan shows the job would wait just as long with nobody ahead of it, because the only free node is drained.

## One change, tested first

```console
$ wwslurm whatif --drain 'gpu[01-02]' --start +3h --until +7h
Delayed: 1   sooner: 0   can no longer be placed: 0
Median delay 3h00m, worst 3h00m, 9.0 node-hours pushed back.
Running job 1 holds gpu[01-02] until 2026-12-22 14:18:44, past the start of the drain window.
```

The same command exits non-zero when a delay passes a limit you set, so a maintenance request can carry its own impact check.

## How it was verified

Both terminal captures above come from a Slurm 25.11 controller with eight nodes running on one host, built from source for testing. On that cluster:

- The planner's start times matched Slurm's own backfill estimates within one minute.
- With four identical running jobs and a higher-tier job needing two nodes, the stock preempt plugin requeued jobs 1 and 2. `preempt/lostwork` requeued whichever two jobs had just reported a checkpoint.
- Under simulated storage pressure, a job carrying I/O tokens waited with reason `Licenses` while an untagged job started, and it ran once the pressure cleared.
- A job asking for trusted nodes avoided the node the trust score had marked suspect.

That is a functional test, not a production record. The tools have not yet run on a production-size cluster, the kernel probes have not been loaded into a kernel, the GPFS probe has not been run against a live filesystem, job fingerprints have not been run against a live accounting database, and the Slinky controller has not been run against Kubernetes. The repository's README states the status of each piece and includes the scripts to repeat every check.

## Kernel probes

A second set of tools runs on the compute nodes as eBPF programs and gives the scheduler facts only the kernel has: [what each job is doing to GPFS, Lustre and NFS](https://research.wirewalk.com/tools/slurm/kernel/), when it last wrote a checkpoint, hardware faults as they happen, what an out-of-memory victim's memory was made of, which user programs are running outside any job, and network traffic and power per job. There is also an experimental sched_ext scheduler that runs job tasks ahead of system daemons.

These have a different status from the tools above. The programs compile clean and their user-space side is unit-tested, but none has been loaded into a kernel yet. The repository includes a self-test that loads them on one node, exercises them and unloads them in about ten seconds. I describe the design and its limits in [What the kernel knows about a Slurm job that the scheduler does not](/writing/slurm-ebpf-per-job-kernel-visibility/).

## Where to start

Start the recorder and use `explain`. Both only read from the controller. Everything that changes cluster state prints the commands it would run and waits for `--apply`.

If you want the tools fitted to your scheduler policy, or the preemption plugin built and tested against your Slurm version, that is part of [Slurm and workload management](/services/slurm-workload-management/).
