---
layout: post
title: "Validate Slurm job-step resource isolation before overlapping HPC phases"
seo_title: "Slurm srun Exact vs Overlap: Parallel Job-Step Resource Acceptance"
description: "Separate job allocation from step allocation, qualify concurrent CPU and memory requests, and reject accidental overlap or serialization before benchmarking pipelines."
summary: "A resource-budget oracle distinguishes disjoint step placement from unintended sharing; a documented reserved-node probe checks actual granted and effective resources."
date: "2027-01-01T21:31:39-05:00"
category: Scheduling
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/slurm-exact-overlap-job-step-admission/
tags: [HPC, Slurm, Scheduling, Job Steps, Placement, Isolation, Reliability, Benchmarking]
content_type: Technical guide
domain: HPC scheduling and resource management
reference_topics: [schedulers, os-kernel, parallel-programming, reliability, benchmarking]
---

An HPC workflow can place preprocessing, simulation, and checkpoint staging within one Slurm job allocation. For a carefully designed pipeline, some of these activities could run in parallel. But issuing multiple background srun commands does not itself establish concurrently usable resources. One step may claim a broad part of the allocation and delay another step even though the actual work uses little of it. Alternatively, an overlap option may permit steps to run on shared CPUs or memory, producing misleading performance or exhausting capacity.

The unit of interest is the step inside the job allocation, with the site's actual consumable resource and enforcement configuration. This is distinct from partition-level oversubscription across jobs or a heterogeneous job's distinct components. The documented version baseline is [Slurm 24.11.5 srun](https://manpages.debian.org/trixie/slurm-client/srun.1.en.html) and [scontrol](https://manpages.debian.org/trixie/slurm-client/scontrol.1.en.html), as packaged in Debian trixie. A small synthetic disjoint-budget oracle ran locally. No Slurm controller, actual allocation, affinity enforcement, or production workload was executed.

## Specify the step boundary rather than relying on requested task count

The srun manual for this release says that a step normally has access to all non-GRES resources on each node in its step allocation, unless the exact policy is used. The --exact option restricts the step to requested resources. In this release, explicitly specifying --cpus-per-task also implies --exact, while the default one CPU per process does not. This version-specific relationship is easy to miss when comparing a shell command that mentions a small task count against one that specifies CPU count explicitly. Account for inherited environment settings from the encompassing job, rather than assuming that omission from a command line proves the effective option was absent.

By default the step resources are not shared with other parallel steps; another request can block or be rejected until its requested resources are available. Completion of srun is not always immediately equivalent to release of every step resource, because teardown, plugins or epilogs can introduce a delay. The manual also describes --overlap: the step may share CPUs, memory and generic resources with other steps, including steps that did not themselves request overlap. It is not an option that reserves a new independent share of the node.

| Step behavior | Intended result | What must be verified |
| --- | --- | --- |
| Default broad reservation | A step may use all non-GRES resources assigned on its selected nodes, subject to effective options. | Whether the actual step request leaves capacity for other steps. |
| Explicit exact CPUs and memory | Limit access/request to the specified step resources under site configuration. | Actual granted CPU and memory quantities and enforcement. |
| Overlap | Permit sharing with other steps. | Whether sharing is intentional, safe and within the whole-job resource budget. |

Do not confuse a scheduler resource assignment with physical isolation. CPU allocation units can vary by site configuration, for example cores versus threads. Task binding and cgroup enforcement require their relevant plugins and settings. The srun memory option reports requested memory per node; the manual explicitly cautions that memory limits are not strictly enforced without an appropriate mechanism. A memory request therefore does not prove isolation of an arbitrary process. In accelerator workflows, also review GRES requests, per-step device assignment, and the applicable device-cgroup policies; the CPU-only example below is intentionally not a GPU-sharing qualification.

## Demonstrate the resource-budget decision using synthetic inputs

Assume a fictional single-node job containing four allocatable CPU units and 256 MiB of allocatable memory. Two intended tasks need two CPU units and 96 MiB each. If the first step's broad assignment consumes the entire job resource budget, the second cannot fit as a disjoint request. If both have exact requested budgets, they fit in these simplified arithmetic categories. A different memory demand or CPU count can make the request fail, even if the other dimension fits.

The following Python fixture models only independent scalar capacities. It omits node packing, per-task CPU affinity, memory enforcement, cleanup delay, scheduler and plugin behavior, GRES, and all actual resource reservations. It does not model or certify how Slurm handles an overlap option. Save as step-budget.py.

```python
from dataclasses import dataclass
@dataclass(frozen=True)
class Budget:
    cpus: int
    mib: int

capacity = Budget(4, 256)
a = Budget(2,96)
b = Budget(2,96)

def fits_disjoint(used, request):
    return (used.cpus + request.cpus <= capacity.cpus and
            used.mib + request.mib <= capacity.mib)

cases = [
    ("implicit broad step A", capacity, b, False),
    ("exact step A", a, b, True),
    ("CPU-fit but memory-excess", Budget(2,200), b, False),
    ("memory-fit but CPU-excess", Budget(3,96), b, False)
]
for label, used, request, want in cases:
    got = fits_disjoint(used, request)
    print(f"{label}: disjoint step B fits={got}")
    assert got == want
print("nondisjoint overlap intentionally not an isolation pass")
```

Actual local execution January 1, 2027:

```console
$ python --version; python step-budget.py
Python 3.12.16
implicit broad step A: disjoint step B fits=False
exact step A: disjoint step B fits=True
CPU-fit but memory-excess: disjoint step B fits=False
memory-fit but CPU-excess: disjoint step B fits=False
nondisjoint overlap intentionally not an isolation pass
```

This is a known-answer arithmetic constraint, not Slurm output. The broad example deliberately treats the entire resource budget as assigned to illustrate the risk, not a claim about every effective srun invocation. In a real multi-node job, independent totals are insufficient: each step's node placement, per-node memory and CPU availability, and any other requested resources must be feasible together. A step that could fit on one available node can still wait because its request inherited multi-node geometry or an incompatible resource requirement.

## Inspect the actual allocation and qualify harmless concurrent steps

Only run the documented procedure in a dedicated CPU-only staging allocation that the scheduler owner authorizes for this test: one node, at least two usable schedulable CPU units and enough memory to satisfy both explicit step requests plus controller/application overhead according to site accounting. Ensure no other job steps are competing for these resources, the job has its approved short maximum duration, and the installed Slurm release supports the documented options. If the site memory minimum exceeds the sample request, adjust both requested values and the allocation consistently.

Before launching any additional step, inspect actual job metadata with read-only commands:

```bash
: "${SLURM_JOB_ID:?Run inside the approved test allocation}"
srun --version
scontrol show job "$SLURM_JOB_ID"
```

The following script runs only two tiny shell/sleep probes, each explicitly requesting a single CPU and 64 MiB of memory. Its short sleep creates a window for comparing step lifetimes; no GPU, stress, real computation or deliberate memory exhaustion is involved. Use a private scratch directory for logs. The immediate option sets a bounded wait for step resources. Do not replace a resource rejection with --overlap just to get a green comparison.

```bash
: "${SLURM_JOB_ID:?Run inside the approved test allocation}"
work=$(mktemp -d "$PWD/steps.XXXXXXXX")
run_probe() {
    srun --immediate=5 --exact --nodes=1 --ntasks=1 \
         --cpus-per-task=1 --mem=64M bash -c '
        date -u +%FT%T.%NZ
        printf "step=%s node=%s\n" "$SLURM_STEP_ID" "$(hostname)"
        grep "^Cpus_allowed_list:" /proc/$$/status
        sleep 4
        date -u +%FT%T.%NZ
    ' >"$work/$1.log" 2>&1
}
run_probe first & a=$!
run_probe second & b=$!
if wait "$a"; then ra=0; else ra=$?; fi
if wait "$b"; then rb=0; else rb=$?; fi
printf 'first=%s second=%s\n' "$ra" "$rb"
cat "$work/first.log" "$work/second.log"
```

Record actual start and end times, identities, statuses and the permitted CPU masks. Two zero exit statuses alone do not establish that the probes overlapped in time or that their CPU masks were disjoint. If timing does not overlap, mark concurrency unproven and investigate admission delay or cleanup. Compare masks against the relevant site CPU allocation unit including SMT siblings if the application promises core isolation. Capture actual step records through approved scheduler accounting or scontrol while active. Check actual effective memory boundaries through the site's approved cgroup observations; never infer a memory-isolation pass merely because the low-memory sleep probes completed.

## Use application correctness and complete elapsed time as acceptance gates

For the real pipeline, test the incumbent sequential steps and the candidate concurrent exact steps with equivalent allocation, input and output validation, resource quantities and filesystem environment. A storage stage could contend with solver I/O even if CPU sets do not intersect. Capture progress and resource pressure for each phase, stage handoff timing, total correctly completed workflow time and missed or failed work. Report any intentional shared-resource case separately and have the application owner approve that design before testing it.

If the second step blocks or rejects, preserve the resolved resource request, scheduler messages and node eligibility. Inspect inherited options, per-node packing and whether the previous step's resources have actually been reclaimed. If the overlap route completes but shares resources where isolation is required, it fails the stated contract regardless of its raw throughput. Return to the prior validated sequence or allocation in a replacement staging job; do not modify the cluster's global sharing policy to make a single benchmark pass.

Repeat after changing the scheduler version, resource selection or cgroup policy, job geometry, step launch method or workflow handoff. Promote concurrency only if the actual step lifecycle, effective resources and complete valid workflow result agree with the declared design.

Primary references: [Slurm 24.11.5 srun](https://manpages.debian.org/trixie/slurm-client/srun.1.en.html) and [scontrol](https://manpages.debian.org/trixie/slurm-client/scontrol.1.en.html), reviewed January 1, 2027.

Read next: [Slurm heterogeneous component placement](/writing/slurm-heterogeneous-job-component-placement/), [HPC effective CPU placement](/writing/hpc-cgroup-cpuset-effective-placement-acceptance/), [Slurm node feature matching OR](/writing/slurm-static-feature-matching-or-placement/).

Related engineering method: [Qualify Slurm SPANK options across launcher and compute-task contexts](/writing/slurm-spank-context-option-handoff-qualification/).
