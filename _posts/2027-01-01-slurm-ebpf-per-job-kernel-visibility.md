---
title: "What the kernel knows about a Slurm job that the scheduler does not"
date: "2027-01-01 11:00:00 -0500"
category: "HPC Operations"
tags: ["Slurm", "eBPF", "GPFS", "Linux Kernel", "Observability", "Open Tools"]
summary: "Slurm schedules on what a job asked for. The kernel sees what it does: parallel-filesystem I/O, checkpoint writes, the makeup of memory at an OOM kill. A design for bringing that back to the scheduler with eBPF, and what is and is not verified yet."
seo_title: "Per-Job Kernel Visibility for Slurm with eBPF: I/O, Checkpoints, OOM"
description: "A design for eBPF probes on Slurm compute nodes: per-job GPFS, Lustre and NFS I/O, automatic checkpoint detection, fault events, OOM forensics, stray processes, network and power accounting. Includes the limits and the current test status."
---

Slurm makes its decisions from a request: so many nodes, so many GPUs, so much memory, for so long. Once the job starts, the scheduler's picture of it barely changes. The kernel's picture changes every microsecond. It knows which filesystem the job is reading, when it last closed a two-gigabyte file, and what its memory consisted of when the OOM killer chose it.

This article describes a set of open [kernel probes for Slurm](https://research.wirewalk.com/tools/slurm/kernel/) that carry some of that back to the scheduler. Read the status section before anything else: this is a design with compiled code, and it has not yet run in a kernel.

## The gap that matters most: parallel filesystem I/O

With cgroup v2, each job has an `io.stat` file. On an HPC cluster it is close to empty. The io controller accounts for block devices, and a job's I/O to GPFS, Lustre or NFS never touches a local block device. The one place the kernel offers per-job I/O numbers is blank exactly where the cluster does its I/O.

The numbers exist one layer up. Every `read` and `write` system call passes through the VFS, where the kernel knows both the calling task's cgroup and the filesystem type of the file. A small eBPF program attached there can keep counters keyed by job and filesystem: bytes and calls read and written, opens, fsyncs.

That changes what storage back-pressure can do. The [budget governor](/lab/slurm-tools/) I described earlier holds I/O-heavy jobs in the queue when the filesystem is saturated, but it relies on a token count guessed at submit time and a latency probe. With per-job counters it can act on measured megabytes per second, and an administrator can answer "which job is doing this" in one command.

What this does not see: I/O through `mmap`, io_uring, or `splice`. A job that memory-maps its dataset will look idle. That is a real hole for some workloads, and it should be stated next to every number the probe produces.

## Checkpoints without asking the job

[Lost-work preemption](/writing/slurm-preemption-least-lost-work-checkpoints/) needs to know when each job last saved. The first version asked jobs to report it. Most will not.

The kernel can see a checkpoint happen: a job writes a large amount into one file and closes it. The same VFS probe tracks bytes written per open file, and when the last reference to a file is dropped with more than a threshold written, records the time and the file name against the job. An agent on the node then sets the checkpoint mark on the job.

The weakness is obvious once stated. A job writing large output shards also closes large files. Without a filter it would appear to checkpoint constantly and become the preferred preemption victim while having saved nothing it can restart from. The agent therefore only counts files whose names look like checkpoints. That is a guess about naming conventions, and each site has to check it against what its users actually write.

## Smaller probes, same pattern

**Faults at the source.** Memory errors and machine checks have kernel tracepoints. NVIDIA Xid events do not, because the driver only announces them in the kernel log, so that probe watches the console tracepoint for lines that begin with the Xid prefix. All of them land in one event log that feeds the node trust score, with no log shipping in the path.

**OOM forensics.** `OUT_OF_MEMORY` tells a user nothing about what to change. At the moment a victim is chosen, recent kernels report how much of its memory was anonymous, file-backed and shared. Mostly anonymous means the job needs a larger request. Mostly shared usually means files in `/dev/shm` counted against the job's limit, and a larger request is the wrong fix.

**Strays.** `pam_slurm_adopt` handles SSH. It does not handle cron or `systemd --user`. An LSM hook on exec can record every ordinary-user program started outside a job cgroup, and refuse it if told to. It ships record-only, because the first week's list always contains something you want to keep.

**Network and power per job.** Packets can be counted by the job that owns the socket, though RDMA bypasses the kernel and stays invisible. Power needs no eBPF at all: RAPL counters divided by each job's CPU time, plus GPU draw from `nvidia-smi`, with system and idle power reported as unattributed.

## Why not a kernel module

A compute node already pins its kernel for the filesystem client, the InfiniBand stack and the GPU driver. Each out-of-tree module is another thing that must be rebuilt and retested before any kernel update. eBPF programs are loaded into the running kernel, checked by its verifier, built once for all nodes and removed with one command.

There is a cost. eBPF is good at observing and limited at enforcing. Throttling a job's GPFS I/O inside the kernel would need a real module or changes in the filesystem client. The design here accepts that: measure in the kernel, enforce in the scheduler, where Slurm already knows how to make a job wait.

## Status, stated plainly

The nine eBPF programs compile clean with warnings as errors. Their user-space side, which decodes the kernel maps and turns them into scheduler inputs, has 27 unit tests, including a check that the Python and C struct layouts agree. Three of the tracepoint layouts the programs depend on were read from a live 6.18 kernel and match.

None of the programs has been loaded into a kernel. The environment they were written in refuses the `bpf()` system call. So the kernel verifier has not judged them, the attach points are unconfirmed, and no counter has been compared with real I/O. The sched_ext scheduler in the same repository has never scheduled a task.

The repository includes a self-test for exactly this reason. On one node it loads the probes, does 100 MB of I/O inside a stand-in job cgroup, checks the counters and the checkpoint record, exercises network accounting and the stray log, and unloads everything. Until that passes on real hardware, treat everything above as a design you can read and build, and nothing more.

Code, tests and the reference are in the [wirewalk-research repository](https://github.com/wirewalktech/wirewalk-research/tree/main/slurm-tools/kernel).

Read next: [Preempt the Slurm job with the least to lose](/writing/slurm-preemption-least-lost-work-checkpoints/), [A pending Slurm job deserves a cause, not a reason code](/writing/slurm-pending-job-causal-chain-explain/).
