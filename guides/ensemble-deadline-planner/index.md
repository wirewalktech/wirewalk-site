---
layout: resource
title: "HPC ensemble deadline and license capacity planner"
seo_title: "HPC Ensemble Deadline Calculator: CPU, GPU, Memory and License Capacity"
description: "Estimate a fixed-wave completion budget for independent HPC simulation members, including per-node resource packing, bounded retries, job concurrency and license limits."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable capacity planning tool
permalink: /guides/ensemble-deadline-planner/
---

A scientific parameter sweep may need fifty accepted simulations before a design review, not merely fifty submitted jobs. A purchase of additional CPU cores cannot shorten the campaign if the effective concurrency is determined by per-node memory or a shared license pool. This worksheet makes those constraints explicit before an architect requests resources or compares offers.

Download the [Python planner](/assets/lab-tools/ensemble-deadline-planner.py) and [synthetic planning fixture](/assets/lab-tools/ensemble-deadline-fixture.json) (MIT [license](/assets/lab-tools/LICENSE.txt)). It is an offline Python 3 standard-library tool; it does not submit jobs, query license servers, access clusters or change configuration. Its output is a conditional planning model, not a measured schedule.

## Establish one workload class

Use one homogeneous group of **independent, single-node** attempts: identical requested resources, software mode, license feature demand and approved time bound. Choose a duration that includes setup, computation, result validation and successful output publication. Use a measured, representative pilot distribution to choose the bound; a percentile used as a bound is an explicit risk assumption, not a guarantee. Treat any deadline as a planning target until the actual workload has passed acceptance.

| Field | Meaning |
| --- | --- |
| members | Number of distinct scientifically accepted member results required |
| extra_attempts | Additional complete attempt budget (for bounded retries, not extra accepted members) |
| nodes | Identical eligible nodes simultaneously available to this campaign |
| cores_per_node, memory_gib_per_node, gpus_per_node | Usable physical cores, GiB of RAM and eligible indivisible devices per node after reserves |
| cores_per_attempt, memory_gib_per_attempt, gpus_per_attempt | Demand of each single-node attempt, including runtime overhead |
| license_units_available, license_units_per_attempt | Actually usable homogeneous capacity and demand; use zero per attempt only for a genuinely unconstrained license dimension |
| concurrency_cap | Maximum policy, application or storage-safe simultaneous attempts |
| attempt_seconds | Bounded complete-attempt time, in seconds |
| wave_overhead_seconds | Additional delay per wave, including any agreed bounded dispatch gap |
| fixed_overhead_seconds | One-time campaign overhead such as staged input validation and final reconciliation |
| deadline_seconds | Total available window in seconds |

All values are integers from zero through 10^12. Members, nodes, available cores and RAM per node, cores and RAM per attempt, concurrency cap, attempt time and deadline must be positive; a zero concurrency cap is invalid rather than a modeled hold. Do not convert installed memory directly to usable memory, count GPU sharing slots as equivalent discrete accelerators, or sum licenses across incompatible features and independent servers. A single-node model cannot allocate a GPU from one node and RAM from another. For a multi-node or heterogeneous rank topology, use an explicitly tested placement method instead.

## How the model computes the window

For each node, take the minimum of the integer floors of available resource divided by per-attempt demand; omit the GPU constraint only for a CPU-only attempt. Multiply that per-node slots count by the number of identical available nodes. Then apply the campaign cap and the floor of license availability divided by per-attempt demand (omit the license dimension only if demand is zero).

Total attempts = members + additional attempts. Waves = ceiling(total attempts / concurrent slots). Planned finish = fixed overhead + waves × (attempt time + wave overhead). The model assumes simultaneous starts within each wave, full duration even for partial waves, sequential waves and no inter-wave gap beyond the declared overhead. Resource-second budgets cover attempt durations only, not whole-node reservation idle time or billing rules.

The max-attempts field is modeled capacity in the window, even if it exceeds campaign demand. A no-slot result is infeasible under the supplied limits. A negative slack result fails this schedule model; it does not establish that a real scheduler could not finish earlier with a faster workload or different overlap. Positive slack means the model fits, not that retries will succeed or queue and license access are guaranteed.

## Run the known-answer fixture

The synthetic input describes fifty members and four additional attempts. Ten nodes each have 64 cores and 256 GiB usable RAM. An attempt uses 16 cores and 80 GiB RAM, so memory permits only three slots per node. The hypothetical shared pool holds 24 license units at two per attempt, restricting the campaign to 12 slots despite 30 packed node slots. The 16-task policy cap is not the binding constraint.

In a new local working directory containing both downloads:

```bash
python3 ensemble-deadline-planner.py ensemble-deadline-fixture.json
```

The actual fixture execution on January 1, 2027 returned the following selected fields (the full output contains packing, budgets and constraints):

```json
{
  "attempts_budgeted": 54,
  "concurrent_slots": 12,
  "decision": "hold-deadline",
  "max_attempts_in_window": 48,
  "planned_finish_seconds": 19200,
  "slack_seconds": -1200,
  "slots_per_node": 3,
  "waves": 5
}
```

The five-hour target is missed by twenty minutes in this model. Adding compute alone cannot change the license cap. If a **separately approved and actually available** homogeneous pool were 36 units, keeping all other assumptions fixed, the 16-task policy limit would bind: four waves, 15,480 seconds and 2,520 seconds of slack. The automated tests verify that counterfactual. These numbers are deliberately synthetic, not a vendor token schedule or measured solver performance.

Exit code 0 means fits-model; 1 means hold (no slot or insufficient time); 2 means invalid input. Save both the scenario and output together with the review decision. Twelve local deterministic unit tests passed, covering resource fragmentation, GPU and license constraints, partial waves, exact boundary, overhead, malformed fields and CLI error semantics.

## Turn the calculation into an admission plan

For a Slurm deployment, review your installed release's [job-array documentation](https://slurm.schedmd.com/job_array.html), [licenses guide](https://slurm.schedmd.com/licenses.html) and [advanced reservation guide](https://slurm.schedmd.com/reservations.html) (official documentation checked January 1, 2027). Slurm array concurrency limits bound simultaneous array tasks but do not promise slots; scheduler-side license reservations explicitly represent configured shared resources, not vendor entitlement or observed checkout. Confirm the installed release, site policy, effective allocation, actual feature usage and authorization before requesting any reservation. The planner creates none.

1. Record pilot status, exact input and software versions, memory high water, per-attempt elapsed times, CPU/GPU allocation and verified license feature demand. Retain failed attempts and slow cases.
2. Choose a realistic storage and compute concurrency cap by a separate controlled concurrent run. Measure launch delays and staging, including any shared filesystem contention. Add bounds for approved fallback; do not assume inter-wave delays vanish.
3. Reconcile the input with scheduler visibility and the license administrator. Test at a small concurrency first, then at the proposed cap under realistic load. Ensure every member ID produces exactly one scientifically accepted output, even when attempts are retried.
4. Recompute for degraded operation (fewer eligible nodes, reduced license availability, a slower time bound). Compare budget, cost of idle reserved resources and expected accepted work, not only attempted task counts.
5. Require a representative deadline rehearsal before procurement or a contractual completion commitment. If the rehearsal misses the target or results are invalid, stop expansion and revise the assumptions; no capacity acceptance follows from this arithmetic alone.

Use the [strong-scaling allocation gate](/guides/strong-scaling-gate/) if a single member can use more processors, the [license reservation reconciliation guide](/writing/slurm-license-token-admission-reconciliation/) for shared feature demand, and the [benchmark evidence integrity tool](/guides/benchmark-evidence-integrity/) to retain workload records. [HPC application guides](/applications/) supply domain-specific correctness methods.

For an observed cohort, use the [HPC admission timestamp audit](/guides/admission-timestamp-audit/) to check release, submission, eligibility, execution and acceptance clocks without losing rejected or unobserved cases.
