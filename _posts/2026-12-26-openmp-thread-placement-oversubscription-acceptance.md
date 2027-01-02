---
layout: post
title: "Prove OpenMP thread placement inside a scientific batch allocation"
seo_title: "OpenMP Thread Affinity and Oversubscription: HPC Acceptance Test"
description: "Use a small Linux OpenMP probe, CPU affinity masks and application timing to validate hybrid MPI/thread placement without trusting nominal core counts."
summary: "Measure the thread team, assigned CPU places and actual execution CPU before tuning scientific kernels or buying additional cores."
date: "2026-12-26T12:03:00-05:00"
category: Benchmarking
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/openmp-thread-placement-oversubscription-acceptance/
tags: [OpenMP, Slurm, NUMA, CPU, Benchmarking, HPC]
content_type: Technical guide
domain: Scientific software
---

An OpenMP process configured for eight threads is not proof that it has eight dedicated physical cores. Scheduler CPUs, Linux hardware-thread identifiers, OpenMP places, MPI ranks and numerical library thread pools describe different layers of execution. If they disagree, scientific computation can spend time sharing cores, migrating across NUMA domains or contending for bandwidth despite correct node-level allocation.

The [OpenMP 5.2 places specification](https://openmp.org/spec-html/5.2/openmpsu281.html) defines place lists, including abstract names and explicitly enumerated execution resources; the interpretation of resource IDs and some abstract names is implementation-defined. [OpenMP 5.1 binding rules](https://www.openmp.org/spec-html/5.1/openmpse61.html) describe disabling affinity and policies such as close and spread. This guide uses Linux with an OpenMP-enabled GCC build and a scheduler CPU allocation. Other runtimes and compiler options need their own validation.

## 1. Inspect the process boundary first

Run these inside an authorized compute allocation, ideally from the same task invocation as the solver. Do not rely on `lscpu` from a login node or request a larger affinity mask than the job owns.

```bash
grep Cpus_allowed_list /proc/self/status
lscpu -e=CPU,CORE,SOCKET,NODE
printf 'OMP_NUM_THREADS=%s\n' "${OMP_NUM_THREADS:-unset}"
printf 'OMP_PLACES=%s\n' "${OMP_PLACES:-unset}"
printf 'OMP_PROC_BIND=%s\n' "${OMP_PROC_BIND:-unset}"
```

Check the intended number of worker threads per rank against the CPUs actually granted per rank. Identical CPU labels across different hosts do not imply the same physical CPU, so compare host plus CPU identifier. A thread mask covering two SMT siblings of one core is materially different from two separate physical cores. Also review nested teams and vendor BLAS thread settings; multiple independently threaded libraries can multiply the number of runnable threads.

## 2. Use a tiny placement probe

Download the [OpenMP affinity probe](/assets/lab-tools/omp-affinity-probe.c). It reports the runtime team's size, assigned place number and Linux execution CPU observed once per thread. It performs no performance measurement, uses no sensitive input and invokes no privileged commands.

The following was **actually executed in a local Linux sandbox**, not a compute cluster, using GCC 14.2.0. The explicit synthetic two-CPU mask is valid for that sandbox and should not be copied to an allocation with different CPU IDs. One preliminary run using abstract OpenMP places reported an inability to read the sandbox topology; the explicit places were therefore used to obtain a controlled fixture.

```console
$ gcc --version | head -1
gcc (Debian 14.2.0-19) 14.2.0
$ gcc -O2 -fopenmp -o /tmp/ww-omp-affinity-probe omp-affinity-probe.c
$ taskset -c 0,1 env OMP_NUM_THREADS=2 OMP_DYNAMIC=false 'OMP_PLACES={0},{1}' OMP_PROC_BIND=spread /tmp/ww-omp-affinity-probe | sort
thread=0 team=2 place=0 cpu=0
thread=1 team=2 place=1 cpu=1
$ taskset -c 0,1 env OMP_NUM_THREADS=4 OMP_DYNAMIC=false 'OMP_PLACES={0},{1}' OMP_PROC_BIND=spread /tmp/ww-omp-affinity-probe | sort
thread=0 team=4 place=0 cpu=0
thread=1 team=4 place=0 cpu=0
thread=2 team=4 place=1 cpu=1
thread=3 team=4 place=1 cpu=1
```

Four worker threads in the second fixture share two logical CPUs. Whether CPUs 0 and 1 are separate physical cores was not established; no throughput comparison follows from this demonstration. The CPU is a point-in-time observation, not a complete migration trace. Draw no performance conclusion from the number of lines.

## 3. Replicate within a small scheduler allocation

Compile the probe with the **same OpenMP runtime** as the solver where possible. The following is a proposed Slurm command for a staging job with four available logical CPUs, after checking that the site supports the requested binding mode. It has not been run against Slurm.

```bash
srun --nodes=1 --ntasks=1 --cpus-per-task=4 \
  --cpu-bind=verbose,cores \
  env OMP_NUM_THREADS=4 OMP_DYNAMIC=false OMP_PLACES=cores \
  OMP_PROC_BIND=spread ./omp-affinity-probe
```

In an existing allocation, ensure the step fits the resources already assigned; avoid creating an overlapping step simply to inspect another. Verify the mask and reported topology from inside that step. If abstract places are not supported or do not resolve as intended, use documented explicit places within the permitted CPU mask or the compiler/runtime's supported affinity controls. Treat errors and negative place IDs as incomplete affinity evidence.

For MPI+OpenMP, repeat with the actual rank layout, collect host, rank, mask and observed thread CPUs, and check overlap against the intended node resource map. Use the site's validated MPI launch method rather than assuming a launcher can enforce all OpenMP behavior.

## 4. Compare solver work, not probe speed

Compare close and spread policies (and alternate rank/thread splits where relevant) on matched solver inputs. For each configuration, preserve memory placement, compiler and MPI versions, precision, workload, total allocated cores and NUMA topology. Parallel first-touch initialization can affect page placement; test the real solver initialization path instead of touching a print-only probe.

Record accepted numerical output, wall time, resource-hours and relevant memory-bandwidth observations. Repeat across representative cases. If an affinity change improves one phase but increases I/O, MPI synchronization or output validation time, evaluate the complete workflow. Restore the previously accepted module and affinity settings until a specific configuration passes its workload's gates.

**Sources:** [OpenMP 5.2 places](https://openmp.org/spec-html/5.2/openmpsu281.html), [OpenMP binding](https://www.openmp.org/spec-html/5.1/openmpse61.html), [Slurm srun](https://slurm.schedmd.com/srun.html). Local probe execution only; no HPC performance measurement is claimed.

[More in the HPC engineering field library](/guides/engineering-field-library/#scientific-workloads).

Related engineering method: [Qualify OpenMP target data updates across host and device phases](/writing/openmp-target-data-update-phase-qualification/).
