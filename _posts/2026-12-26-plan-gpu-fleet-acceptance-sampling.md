---
layout: post
title: "Plan GPU fleet acceptance sampling without hiding defective nodes"
seo_title: "GPU Cluster Acceptance Sampling: Node Tests and Defect Risk"
description: "Calculate fleet acceptance sample sizes, define full-fleet gates, and stratify GPU, NIC, firmware and rack testing by actual procurement lots."
summary: "Use exact sampling arithmetic for expensive tests without treating a clean sample as proof that every GPU node is healthy."
date: "2026-12-26T12:05:00-05:00"
category: Benchmarking
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/plan-gpu-fleet-acceptance-sampling/
tags: [HPC, GPU, Procurement, Benchmarking, Acceptance]
content_type: Technical guide
domain: Cluster acceptance
---

A fleet-wide inventory scan and a full six-hour burn-in on every server are different acceptance activities. The first is inexpensive enough to require on every purchased node; the second may dominate a delivery window. Choosing five convenient nodes for burn-in is not a sampling plan. It is an uncontrolled selection that can systematically miss a rack, assembly revision or cable batch. A clean result is weak evidence if the purchaser does not know which units the test actually represents.

This article describes an offline planning screen, not an endorsement of sampling away critical safety, data-integrity or compatibility tests. It extends the [cluster acceptance guide](/guides/cluster-acceptance/) with an explicit lot model and an independently reviewable gate.

## Separate full-fleet tests from expensive sampling

Every node should receive an identified inventory record: chassis and board identifiers, CPU and accelerator enumeration, memory capacity, versions of BIOS/BMC/accelerator and NIC software, storage identity, negotiated link state, clock and telemetry availability, and admission/readiness state. Verify that the observed inventory is the purchased configuration, not simply that the discovery process returned successfully. Run the approved nondestructive basic correctness checks on every unit. Keep a failed or untested unit outside the accepted pool.

Use a separate decision for longer tests, such as sustained application replay, long-duration simultaneous communication and compute, or repeated isolated-node validation. The acceptance plan must state the test's sensitivity: a memory correctness test need not expose an intermittent network fault. Test a sample only where skipping the long test on another unit is genuinely permitted by the responsible engineering owner and purchasing specification.

Define the fleet lot before sampling. Useful strata can include server SKU, assembly batch, image revision, accelerator type, rack/power domain and NIC/optical revision. Some strata overlap; do not add samples as though they were independent. Freeze and record the eligible node IDs and random-selection seed before the supplier or operator starts the test. Do not allow convenient substitutions after a node fails.

## Calculate the probability of seeing a defect

The [NIST engineering statistics handbook on lot acceptance sampling](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc211.htm) explains sampling without replacement from a finite lot. Given N exchangeable units, an assumed D defective units and a sample of n distinct uniformly selected units, the probability of detecting at least one defective unit is one minus C(N-D,n)/C(N,n). Here C is the number of combinations, with the numerator zero when n exceeds N-D. This screen assumes perfect detection for the specific defect under the test. Correlated failure modes and imperfect sensitivity require additional treatment.

The [offline Python planning utility](/assets/lab-tools/fleet-acceptance-planning.py) uses integer combinations and exact fractions before formatting the result. It was executed against a modeled 128-node lot with six assumed defective nodes. This is planning arithmetic, not a report of observed bad nodes.

```console
$ python3 fleet-acceptance-planning.py sample --population 128 --defective 6 --target .95
population=128 assumed_defective=6
minimum_sample=50 detection_probability=0.952642
```

If the technical concern is a single defective node, the same 50-of-128 sample gives only 39.1% detection probability. That is why the defect assumption and acceptance risk must be visible. A no-failure sample does not establish that fewer than six real nodes are defective, nor does it estimate the probability of a defective node conditioned on passing. A separate statistical plan would be needed to bound that risk. The [NIST operating-characteristic discussion](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc243.htm) provides the broader framework.

## Decide what a failure means before testing

- Stop release for a safety or correctness failure; quarantine the affected scope and preserve evidence.
- For a performance failure, record the exact workload, reference configuration and deviation. Investigate whether the failure shares a firmware, rack, cable or configuration characteristic with unsampled units.
- If a systematic factor changes, create a new candidate lot or repeat the relevant full-fleet gate; do not combine pre-fix and post-fix observations.
- Establish supplier remediation and retest responsibilities, with explicit disposition for untested and failed units. Record exception approvals separately rather than treating an exception as a passing result.

Choose representative multi-node groups independently from the node sample. A uniform node draw cannot establish collective performance on every routing domain; the group, rail and switch choices are distinct samples. Rotate through the physical inventory using a reviewed topology record.

## Preserve a defensible delivery packet

Document the lot freeze, random draw, rejected tests, raw evidence, result criteria, defect assumption, selection mechanism, missing observations and requalification trigger. A one-page summary can communicate risk, but it must link to per-unit evidence. Acceptance sampling is not operational monitoring; continue counting failures by unit, batch and error class after purchase. A new revision or repeated common-mode fault is a reason to revisit the original plan.

The utility's unit tests include exact enumeration of every small-lot sample, target boundary checks and invalid inputs. No physical GPU fleet or reliability test was executed. Pair this approach with [GPU capacity acceptance](/writing/buy-gpu-capacity-your-jobs-can-use/) and [matched-run training acceptance](/writing/audit-training-acceptance-across-matched-runs/) to make the criteria operational rather than a statistical exercise.

[More in the HPC engineering field library](/guides/engineering-field-library/#acceptance).
