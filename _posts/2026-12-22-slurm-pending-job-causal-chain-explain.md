---
title: "A pending Slurm job deserves a cause, not a reason code"
date: "2026-12-22 08:00:00 -0500"
category: "HPC Operations"
tags: ["Slurm", "Scheduling", "Job Troubleshooting", "Open Tools"]
summary: "Turn a pending job's reason code into a chain you can check: which nodes can hold it, who has them, when they free up, and how much of the wait is priority. With an open tool that does the tracing."
seo_title: "Why Is My Slurm Job Pending? Trace the Cause, Not the Reason Code"
description: "Trace a pending Slurm job to the jobs, nodes and reservations holding it, and separate waiting for resources from waiting behind priority, using recorded state and an open explain tool."
---

`squeue` gives a pending job one word: `Priority`, `Resources`, `QOSMaxGRESPerUser`. The word is accurate and nearly useless to the person waiting. They want to know what has to happen before the job starts, and whether anything they or an administrator could change would make that sooner.

I covered the manual investigation in [Why a Slurm job stays pending when nodes look idle](/writing/slurm-pending-jobs-priority-backfill-qos/). This article is about doing the same trace mechanically, every time, with the open [Slurm tools](/lab/slurm-tools/) I now use for it.

## What a complete answer contains

A pending job that is eligible to run is waiting for one of two things. Either the resources it needs are occupied, or they would be free in time but higher-priority work is planned onto them first. The reason code blurs these. `Priority` only says the job is not first in line. It does not say whether being first would help.

A useful answer has four parts:

1. Of the nodes in the partition, how many can ever hold this job, and what rules out the rest: wrong shape, a missing feature, down, drained.
2. When the job is expected to start and on which nodes.
3. What releases those nodes: a running job reaching its limit, a reservation ending.
4. Whether the job would start sooner with nobody ahead of it, and if so, which jobs account for the difference.

The fourth part decides what you tell the researcher. If priority is the cause, the conversation is about fair-share, QOS and whether the request could be smaller. If it is not, no policy change will help and the conversation is about the drained node.

## The trace, from one command

This capture is from a Slurm 25.11 test controller with four GPU nodes, one of them drained:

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

Slurm said `Priority`. The trace says the job waits for job 2 to finish on `gpu03`, would wait exactly as long at the front of the queue, and that a fourth node is sitting idle with a drain reason on it. That drained node is the thing to look at.

When priority is the cause, the output changes. On the same cluster, with a three-node job planned ahead of a one-node job:

```text
If it were first in line it would start 2026-12-22 10:02:24; 1h19m of the wait comes from 1 higher-priority job(s) planned on nodes it could use:
    job 2 (root, priority 1, 3 node(s)) planned 2026-12-22 10:22:23 to 2026-12-22 11:22:23
```

## How the explanation is produced

The tool reads `scontrol show jobs --json` and the matching node, partition, reservation and license views. It then builds the plan Slurm's backfill scheduler would build: pending jobs in priority order, each placed at the earliest time enough nodes can hold it for its full time limit, with lower-priority jobs allowed in early only where they delay nothing ahead of them.

It runs that plan twice. Once with the whole queue, which gives the expected start. Once with every other pending job removed, which gives the start the job would get at the front of the line. The difference between the two is the part of the wait that priority explains.

On the test controller the planned starts matched Slurm's own `squeue --start` estimates within a minute. That agreement is the check I would repeat on any cluster before relying on the output.

## What it cannot tell you

The plan assumes each job runs to its time limit, as Slurm's does. Jobs usually finish early, so real starts come sooner than either forecast.

It does not model association or QOS limits. For a job held by `QOSMaxGRESPerUser` or `AssocGrpCpuLimit` the tool names the limit and lists the running work counted against it, then says plainly that the start estimate assumes the limit clears. It also does not model fair-share drift, preemption or topology constraints.

Slurm's estimate gives no slot to a job still waiting on a dependency. This planner does, once the job it depends on has a planned end, so the two can disagree about jobs queued behind a dependent job.

## Keep the history

A reason code is a snapshot. By the time someone asks why their job waited overnight, the state that explains it is gone. The same toolset includes a recorder that polls the controller and stores only what changed, so the question can be asked of a past moment:

```bash
wwslurm record --interval 15 &
wwslurm explain 88213 --at="2026-12-22 02:00"
wwslurm history job 88213
```

The recorder and `explain` only read from the controller, which makes them a safe first thing to run. The code and tests are in the [wirewalk-research repository](https://github.com/wirewalktech/wirewalk-research/tree/main/slurm-tools), and the README states which parts have been run against a real controller and which have not.

Read next: [Test the maintenance window against the queue before you announce it](/writing/slurm-what-if-drain-maintenance-queue-impact/), [Reading Slurm accounting without fooling yourself about efficiency](/writing/slurm-efficiency-accounting-traps/).
