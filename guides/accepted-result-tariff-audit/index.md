---
layout: resource
title: "HPC accepted-result tariff audit"
seo_title: "HPC Cost Calculator: Compare Tariffs per Accepted Scientific Result"
description: "Compare per-allocation HPC tariffs using a common scientific result cohort; include rounded billing, failed attempts, duplicates and fixed charges with an offline tool."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable procurement tool
permalink: /guides/accepted-result-tariff-audit/
---

A quotation based on GPU-hours can be misleading when a provider rounds every allocation to a minimum time quantum, charges for unsuccessful runs, or measures a different set of accepted results from another supplier. Before comparing an offer, agree exactly what scientific work has to be delivered and how allocation charges are counted. Do not equate scheduler completion with a correct scientific result.

Download the [offline Python calculator](/assets/lab-tools/accepted-result-tariff-audit.py) and [synthetic known-answer fixture](/assets/lab-tools/accepted-result-tariff-fixture.json) ([MIT license](/assets/lab-tools/LICENSE.txt)). Python 3 standard library only. No cluster connection, scheduler commands, network or upload. This is a conditional engineering cost model, not a billing system, provider quotation, observed cloud pricing or a recommendation to buy a service.

## Set up a comparable cohort

Choose a list of unique, required case identifiers and an independent scientific acceptance gate for each case. Hash or version the fixed inputs, solver configuration, reference results, validated tolerances and outputs. A completed run that produces an unconverged result or mismatched restart state is rejected. A duplicate accepted run still consumes resources but cannot count as a second required member. Keep unsuccessful runs in the register.

The model compares offers with different billing units (e.g., GPU or node) on **one common scientific cohort**. Each offer uses one unit type and one flat per-unit, per-quantum rate. Input durations represent independently billable allocations where each allocation is a single attempt; do not enter subjobs or tasks again if they are already covered by the same charged reservation. Do not substitute raw utilization seconds for billed seconds. It does not infer per-node sharing, overlapping reservations, waived failures, free trial limits, discounts, dynamic tariffs, transfer/storage charges or taxes. If applicable, reconcile these charges explicitly with the provider, and use a different model for tiered, overlapping or variable-unit contracts. A fixed cost can include known common charges allocated once to the cohort only if their scope is documented.

| Input | Meaning |
| --- | --- |
| currency | Shared currency identifier for all tariffs; no FX conversion |
| required_members | Unique common workload case IDs |
| offers[].id | Unique offer label |
| billing_unit | A single billed resource type for this offer |
| quantum_seconds | Contractual increment, applied separately per billable attempt |
| microcurrency_per_unit_quantum | Rate in millionths of the shared currency unit per billed unit per increment |
| fixed_microcurrency | Known fixed charges included once for the entire cohort |
| attempts[].id | Unique charge-bearing allocation record ID within the offer |
| member | Required case to which this attempt belongs |
| allocated_units | Number of constant billed units, positive integer |
| billable_seconds | Positive duration per allocation, established from contract and record |
| accepted | Boolean based on the independently validated output, not scheduler state |

Amounts are nonnegative integer microcurrency units (1,000,000 = one currency unit); attempt counts/durations/rates are bounded and validated. Subsecond fractional allocation durations and rates below a microcurrency unit require a different representation. Record all comparable charges using precisely the same rounding convention before applying the tool. No currency, rate, or tax data is fetched from an external party.

## Calculation

For each attempt, billed quanta = allocated units × ceiling(billable seconds / quantum seconds). Variable cost = sum(billed quanta × rate). Total = variable cost + fixed cost. Accepted members are the set of required case IDs with at least one accepted result, not the number of accepted attempts.

Only offers covering the entire required cohort enter the cost ordering. For incomplete offers, the calculator shows exact cost per **observed** accepted member when any are accepted; that number is descriptive and cannot be compared as if the missing work were delivered. An offer with no accepted results has no per-result denominator. Equal-cost complete offers are tied economically even though IDs sort deterministically.

## Run the local known-answer fixture

Save the two downloads into a scratch directory:

```console
$ python3 accepted-result-tariff-audit.py accepted-result-tariff-fixture.json
```

The synthetic fixture was executed locally January 1, 2027. The following table selects fields from actual calculator output; rates are invented for correctness testing, not commercial price observations.

| Offer | Attempts | Distinct accepted members | Total modeled USD | Result |
| --- | ---: | ---: | ---: | --- |
| minute-tariff | 5 | 3 | 0.380000 | Complete; one rejected and one duplicate accepted attempt charged |
| second-tariff | 3 | 3 | 0.266000 | Complete; lower modeled total |
| incomplete | 2 | 1 | 0.004000 | Hold; two required cases missing |

The minute tariff's five allocations consume 560 unrounded GPU-seconds and 14 billable GPU-minute quanta; the other complete offer uses node-seconds. These quantities are not hardware-equivalent and must not be directly compared. Under the example's declared assumptions the ordering is second-tariff, minute-tariff; no incomplete offer enters the ordering. Exit code 0 means every offer is complete, 1 means at least one is incomplete, 2 means invalid input or read failure. A passing result proves neither invoice accuracy nor future performance.

The 13 local test cases include known-answer totals, duplicate/member/type validation, zero acceptance, fixed-cost treatment and 1,764 deterministic integer rounding boundary combinations.

## Reconcile allocation evidence before modeling

For Slurm-managed workload trials, the official [sacct manual](https://slurm.schedmd.com/sacct.html) describes allocation-only records with `-X`, allocation fields including AllocTRES and elapsed seconds from ElapsedRaw; `-X` omits job-step utilization. The [TRES documentation](https://slurm.schedmd.com/tres.html) explains configured resource and billing weights. These accounting quantities are not automatically the provider's cash invoice; billing TRES is a workload-manager accounting measure and may use facility-specific weighting.

Use the installed site's matching version of `man sacct` and verify permissions before collecting your own approved nonproduction pilot data. As a read-only starting point, after replacing the date arguments with your approved pilot interval, inspect:

```sh
sacct -X -n -P -S 2027-01-01T00:00:00 -E 2027-01-02T00:00:00 \
  --format=JobIDRaw,ElapsedRaw,AllocTRES,State,ExitCode
```

This command is documented, not executed on a cluster by Wirewalk. Keep only the approved cohort and reconcile requeue/array/heterogeneous-job records against actual reservation or billing IDs, avoiding double-charge of parent and child records. Do not export user names, paths, project identifiers or client-sensitive data to a public fixture. Verify separately whether interval boundaries, suspension time, launch failure and reservation periods are charged by the actual written contract. Use provider readback to confirm a sample of charges. Record scheduler state for diagnosis, but use solver or model acceptance evidence to set the boolean in the calculator.

## Make a decision with more than one pilot

1. Set identical scientific correctness and revision gates on each offer; capture configuration, assigned resources and validated output receipts.
2. Separate operational failure, scientific rejection and outputs accepted after retry. Preserve attempts excluded by billing policy in the primary evidence register, and identify precisely why an allocation was not charged rather than discarding failed science.
3. Compare complete cohorts under an agreed fixed tariff; mark missing evidence or changed hardware as hold. Avoid extrapolating a single small synthetic cohort to a procurement commitment.
4. Model contrasting accepted workload mixes, cost uncertainties and repeat pilots. If deadline, throughput, availability or correctness is unacceptable, reject even the cheapest eligible cohort.
5. Before approval, reconcile rounding, setup, license, data, support, capacity reservation and fixed charges with the contract owner. The calculator cannot establish liability or predict cost for an unrun workload.

Related: [GPU-hour cost denominators](/writing/model-hpc-gpu-hour-cost-denominators/), [strong-scaling allocation gate](/guides/strong-scaling-gate/), [ensemble deadline planning](/guides/ensemble-deadline-planner/), [benchmark evidence integrity](/guides/benchmark-evidence-integrity/).
