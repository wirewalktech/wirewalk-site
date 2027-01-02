---
layout: post
title: "Qualify cgroup memory.low and memory.min across HPC job hierarchies before protecting critical workers"
seo_title: "Linux cgroup v2 Memory Protection: Hierarchical memory.low and memory.min Acceptance"
description: "Inspect Linux cgroup v2 ancestor memory protection, proportional oversubscription, reclaim counters and application effects before allocating HPC job protection."
summary: "A hierarchy ledger and bounded staging plan separate requested memory protection from actual demand, effective entitlement, observed reclaim pressure and memory ceilings."
date: "2027-01-01T22:36:16-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-cgroup-memory-protection-hierarchy-qualification/
tags: [Linux, cgroup v2, Memory, Reclaim, Scheduling, HPC, Reliability]
content_type: Technical guide
domain: HPC host architecture
reference_topics: [hardware, os-kernel, schedulers, benchmarking, reliability, observability]
---

A tightly provisioned HPC or AI node can have an assigned set of CPUs and enough nominal memory for an application while still showing long stalls during data loading, process coordination and checkpoint I/O. Some jobs have critical memory-resident workers that should not be displaced by unrelated memory consumers. Linux cgroup v2 exposes memory protection controls for this kind of policy. But a large value in one job's control file is not, by itself, a promise that memory is physically reserved or that the kernel can reclaim no pages from the job. Protection is hierarchical and depends on actual use in sibling cgroups. To assess it, read the policy at the entire relevant hierarchy rather than focusing on a single file.

The reference is Linux [6.12 cgroup v2 memory controller](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html) and [6.12 pressure stall information](https://docs.kernel.org/6.12/accounting/psi.html). Vendor kernel backports, scheduler cgroup layouts and mount options need checking against the installed system. The arithmetic ledger below was executed locally; no protected job or memory reclaim workload was run on a production cluster, and no cgroup policies were written.

## Separate requested protection from limits

Linux 6.12 documents `memory.min` as hard protection inside its **effective** boundary; if reclaimable memory outside the protected groups is exhausted, the OOM killer may need to act. The documentation discourages protecting more memory than is generally available. `memory.low` is best-effort protection: within the effective low boundary, reclaim can still happen if unprotected groups cannot supply enough reclaimable memory. Both boundaries are constrained by ancestor protection. These are reclaim policies, not allocation reservations and not addressing schemes that pin pages to particular NUMA nodes.

The controller's separate `memory.high` and `memory.max` interfaces express throttling/reclaim and hard limit behavior respectively. Their settings can constrain the job even when a low value is present. The exact set of controls exposed to a worker depends on the kernel, enabled controller and cgroup delegation. In particular, a scheduler's job memory request is not automatically a `memory.low` or `memory.min` entitlement. Do not infer one control from the name of a resource in Slurm, Kubernetes or another workload manager.

The kernel documents proportional protection for overcommit: when child groups need more protection than their parent permits, the available protection is distributed in proportion to each child's actual memory usage below its own protection threshold. It is therefore insufficient to total only the configured values; an idle group's request and a busy group's request have different effect. `memory_recursiveprot` changes how protections propagate into subtrees and lets descendants compete within a protected subtree. Its presence or absence is significant and must be recorded. Do not extrapolate a calculation made for one flat set of siblings to task cgroups in multiple levels or to a mounted namespace with hidden ancestors.

For HPC and AI operations, use this distinction to plan what should survive reclaim pressure: a host data pipeline, rank coordination process, metadata cache or control-plane component may need reliability more than bulk throughput. Protection can change which memory gets reclaimed under pressure. It cannot by itself guarantee an elapsed-time objective, HBM residency, application correctness, a particular allocation's page placement, or that the chosen jobs can collectively get their nominal memory allocations. It is especially unwise to set hard protection on all jobs to avoid one workload's observed pressure; this can deprive the kernel of a useful reclaim alternative.

## Run a simple sibling-budget audit

The following independent arithmetic intentionally considers just one parent, a declared effective parent budget, and a flat set of children with observed usage and configured low boundaries. Values are fictional MiB. The model caps each child's demand at its actual usage below the configured boundary, and divides only in the oversubscribed case. It reports protected demand, not all theoretical capacity for future page allocations. It does not model cache eligibility, recursive protection, overage handling, kernel pages and rounding, swap, NUMA, OOM victim selection or the timing of kernel reclaim.

```python
from fractions import Fraction
def distribute(effective_parent, children):
    protected={name:min(current,low) for name,(current,low) in children.items()}
    demand=sum(protected.values())
    if demand<=effective_parent: return protected
    return {name:Fraction(amount*effective_parent,demand)
            for name,amount in protected.items()}
scenarios=[
    ("oversubscribed",600,{"a":(800,500),"b":(900,700)}),
    ("idle b",600,{"a":(800,500),"b":(100,700)}),
    ("small ancestor",300,{"a":(800,500),"b":(900,700)})]
for label,p,children in scenarios:
    effective=distribute(p,children)
    print(label,dict((k,str(v)) for k,v in effective.items()),
          "sum",sum(effective.values()),"MiB")
    assert sum(effective.values())<=p
assert distribute(600,scenarios[0][2])=={"a":250,"b":350}
assert distribute(600,scenarios[1][2])=={"a":500,"b":100}
```

Executed locally January 1, 2027 (ET):

```console
$ python memory_protection_model.py
oversubscribed {'a': '250', 'b': '350'} sum 600 MiB
idle b {'a': '500', 'b': '100'} sum 600 MiB
small ancestor {'a': '125', 'b': '175'} sum 300 MiB
```

With both sibling groups busy, their demand below the low boundaries is 500 + 700 = 1,200 MiB. The parent allows 600 MiB, so their modeled shares are 600 × 500 / 1,200 = 250 and 600 × 700 / 1,200 = 350 MiB. In the second case the second group has consumed only 100 MiB, so the modeled demand fits the budget even though the configured thresholds are unchanged. If another ancestor effectively limits the parent to 300 MiB, the first case gets smaller modeled shares. These are transparent planning calculations under the stated assumptions, not outputs from a real kernel.

The spreadsheet version of this exercise should record integer byte values, usage snapshot times, the policy at each ancestor, and mount options; never use a rounded reported total as an exact admission threshold for production. Keep distinct rows for `min`, `low`, `high` and `max`. Do not add low and min as independent reservations for the same page usage. If the demand changes with job mix, recompute the model for each admitted cohort.

## Inspect the actual hierarchy before touching policy

Run the following read-only commands inside an approved test job. The first two reveal the job-visible mount and process membership; they do not prove that all ancestors are visible. Verify the mapping with the workload manager's administrator because cgroup namespace paths are relative to the namespace root, mount roots can differ, and job membership can point to a task child rather than the relevant scheduler-owned parent.

```bash
uname -r
findmnt -t cgroup2 -o TARGET,ROOT,OPTIONS
cat /proc/self/cgroup
```

Record whether `memory_recursiveprot`, `memory_localevents` or `memory_hugetlb_accounting` is present when applicable to the installed kernel. Do not change mount options or host policy in the course of a workload trial. For the administrators designing the allocation, confirm the hierarchy and controller delegation from the authoritative host view; the workload's account cannot necessarily read hidden ancestor values.

For the next readback explicitly use the administrator-confirmed cgroup directory and its confirmed namespace-visible cgroup2 mount target directory, both within the job's actual visibility. The script reads individual files when accessible and traverses ancestors only as far as the stated mount root. This is a snapshot of configured values and counters, not a kernel forecast. The CGROUP_MOUNT argument must be the corresponding TARGET directory from findmnt (not the ROOT column, which describes the mounted filesystem subtree); a missing file is an unobserved control rather than proof of zero. Never resolve a job ID into a guessed path and write there.

```bash
# Set both values from the authorized staging hierarchy inventory.
: "${CGROUP_DIR:?set confirmed job cgroup directory}"
: "${CGROUP_MOUNT:?set confirmed namespace-visible cgroup mount TARGET}"
d=$(realpath -e -- "$CGROUP_DIR") || exit 1
root=$(realpath -e -- "$CGROUP_MOUNT") || exit 1
case "$d/" in "$root/"*) ;; *) exit 1;; esac
while : ; do
  printf '\n[%s]\n' "$d"
  for f in memory.current memory.min memory.low memory.high memory.max \
           memory.events memory.events.local memory.pressure; do
    if [ -r "$d/$f" ]; then
      printf '%s:\n' "$f"
      cat "$d/$f" || exit 1
    else
      printf '%s: unavailable\n' "$f"
    fi
  done
  [ "$d" = "$root" ] && break
  parent=$(dirname -- "$d")
  [ "$parent" = "$d" ] && exit 1
  d=$parent
done
```

Take two snapshots bracketing the same workload interval. Counter fields are cumulative and their deltas are meaningful only for the same surviving cgroup and counter scope. Linux 6.12 describes the low event in `memory.events` as reclaim below the low boundary (usually a sign of overcommit). By default event counts are hierarchical; the local file provides the current cgroup's non-hierarchical view and mount options can affect interpretation. Compare the job leaf and its relevant parent without adding overlapping hierarchical counts. `memory.pressure` is the cgroup's PSI record and distinguishes partial task stalls ("some") from all non-idle task stalls ("full") according to the PSI model. It is not capacity in bytes. Confirm actual counter changes and application throughput or latency rather than treating the mere presence of a PSI record as a fault. If any boundary is missing, state that the effective protection cannot be established from job view alone.

## Use a bounded staging experiment

The actual pressure and application behavior need a separate administrator-approved diagnostic on an isolated test node. Begin with a modest, representative memory workload that comfortably fits its existing allocation, then repeat with an approved second workload on the same test node. Keep the same job-local memory ceilings, CPU sets, NUMA setup, and inputs. Do not run a host-wide stressor or try to trigger OOM; reject trials with uncontrolled pressure from unrelated jobs. Start with low protection and a small test cohort; hard min needs a separately reviewed recovery plan and is not necessary for the initial trial.

For a bounded shape check, the following worker touches one page at a time in a modest anonymous buffer and retains it for ten seconds. This is not a pressure generator. It supports observing a known active allocation and correlating the test cgroup's usage counters in an already approved memory budget; it is not sufficient in isolation to prove reclaim behavior. The script intentionally caps its request to 64 MiB, and requires the worker to be within a scheduler-granted scratch staging allocation with substantially greater available memory.

```python
import argparse, os, time
p=argparse.ArgumentParser()
p.add_argument("--mib",type=int,default=8)
a=p.parse_args()
if not 1<=a.mib<=64: raise SystemExit("refusing volume outside staging bound")
data=bytearray(a.mib*1024*1024)
page=os.sysconf("SC_PAGESIZE")
for i in range(0,len(data),page): data[i]=1
print("touched pages",(len(data)+page-1)//page,flush=True)
time.sleep(10)
assert all(data[i]==1 for i in range(0,len(data),page))
```

The worker example and four command inventories are not executed kernel-pressure evidence here. Only proceed to an actual shared pressure trial with an owner-approved test topology, explicit per-job caps, a memory safety reserve, stop triggers for system distress and a watcher authorized to cancel diagnostic jobs. Prefer using the application's natural production-shaped data-processing phases in a much smaller staging cohort rather than inflating anonymous allocations merely to compel reclaim.

## Interpretation and release gates

Compare the exact policy and usage snapshots against the runnable application's accepted work: solved cases, validated samples, queue/coordinator response time or correct training updates. For the protected component record its memory-pressure deltas, memory event changes, usable data throughput, and completion latency. For siblings record the same metrics rather than hiding pressure displaced onto another job. Aggregate stability is a better acceptance criterion than improving one process while its peer fails. Record the actual configured protection boundary, observed demand changes, stage geometry and any unavailable ancestor evidence.

Require documented ancestor limits, safe usage reserve, a passing isolated application check, no unexpected hard-limit or OOM event, and acceptable peer workload impact. If the current allocation reveals that low protection is overcommitted, first reassess admission and reserve size with the scheduler administrator instead of escalating min protection. Never raise static protections based on a single snapshot or attempt to reset counters to conceal a fault. Restore the prior test allocation/policy through the scheduler's authorized release process and cancel only your test jobs if a safety threshold is crossed. The read-only observer needs no rollback. No host policy, production cgroup or mount setting should be modified by a reader following the inventory procedure.

Related: [Linux cgroup memory-pressure triage](/writing/linux-cgroup-memory-pressure-triage/), [ancestor CPU bandwidth quota admission](/writing/hpc-cgroup-cpu-bandwidth-ancestor-quota-admission/), and [cgroup controller isolation for checkpoint I/O](/writing/cgroup-io-controller-checkpoint-isolation/).
