---
layout: post
title: "Model GPU-hour costs using provisioned, eligible and accepted hours"
seo_title: "GPU Cluster Cost Model: Provisioned vs Eligible GPU-Hour Economics"
description: "Calculate three distinct GPU-hour cost denominators and compare capacity options with explicit availability, qualification and workload assumptions."
summary: "Understand why cheap provisioned GPU hours can become expensive usable capacity without pretending all allocated work produces value."
date: "2026-12-26T12:05:00-05:00"
category: HPC Architecture
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/model-hpc-gpu-hour-cost-denominators/
tags: [HPC, GPU, FinOps, Procurement, Scheduling, Cost]
content_type: Architecture decision guide
domain: Capacity economics
---

The acquisition comparison often divides the estimated annual GPU cluster cost by the theoretical number of GPU-hours available. This can be useful for hardware capacity planning, but it conceals the costs of nodes held for repairs, unavailable placement groups, qualifying a new software stack and runs failing scientific or service acceptance. On-demand pricing and a theoretical on-premises GPU-hour are therefore not interchangeable.

The [FinOps Foundation unit economics capability](https://framework.finops.org/framework/capabilities/unit-economics/) distinguishes resource-efficiency metrics from units aligned with organizational value. Use this principle to make denominators explicit. This is engineering planning arithmetic, not a vendor quote, forecast, investment recommendation or measured cost of a real cluster.

## Lock the cost and time boundary

Choose a reporting period and one comparable workload class, accelerator type and group geometry. The cost numerator should include agreed fixed allocation for acquisition/lease, hardware support, allocated infrastructure and staffing, plus observed or modeled variable power, cooling, storage, network and software charges. State currency, tax treatment, depreciation or lease assumptions and which shared costs are apportioned. Avoid counting the same shared storage/cooling charge twice. Maintain the raw allocation rule so the numbers can be reproduced.

For metering context, the U.S. Department of Energy's [2024 data center design guide](https://www.energy.gov/sites/default/files/2024-07/best-practice-guide-data-center-design.pdf#page=38) distinguishes facility energy from IT equipment energy in PUE and notes that PUE does not describe overall computing efficiency. Use consistent boundaries and actual energy across the relevant period. A short rack power test is not a measured annual cost.

Define three nested hour totals for one comparable pool:

- Provisioned hours: commissioned physical capacity times elapsed period, before exclusions.
- Eligible hours: provisioned hours that met the documented service, hardware and placement requirements, including idle usable capacity.
- Accepted hours: a specifically defined subset assigned to runs meeting the result or service criteria. This is not GPU busy time, nor a count of tokens or scientific outputs.

The accepted-hour denominator is meaningful only if the same definition is used in all options. Maintain a second productivity metric (cost per validated simulation, accepted training target or SLO-compliant request) because a longer successful job can consume more accepted hours while delivering less value.

## Compute the model locally

The [offline planning utility](/assets/lab-tools/fleet-acceptance-planning.py) calculates total cost per denominator and refuses incomplete or inconsistent nested-hour data. These inputs are modeled monthly numbers, not quotes or counters. The syntax was actually executed:

```console
$ python3 fleet-acceptance-planning.py cost --fixed 180000 --variable 42000 --provisioned 184320 --eligible 150000 --accepted 105000
total=222000.00 cost_per_provisioned_unit_hour=1.2044
cost_per_eligible_unit_hour=1.4800 cost_per_accepted_unit_hour=2.1143
```

A hypothetical 256-GPU pool across 720 hours has 184,320 provisioned GPU-hours. In this input only 150,000 hours are eligible, and 105,000 meet the chosen accepted-work classification. The ratio of accepted to provisioned hours is about 57%. The same total cost can appear to be about 1.20 or 2.11 per GPU-hour depending on the denominator. No real cluster measurement is represented.

A lower acquisition price need not win if restricted configurations or poor job placement materially reduce eligible hours. Ask how spare capacity, repairs, topology constraints and workload mix will affect the two losses. Test sensitivity across multiple documented scenarios rather than picking one preferred utilization figure.

<figure class="lab-figure"><img src="/assets/diagrams/hpc-cost-hour-denominators.svg" alt="Three nested modeled GPU-hour counts with unchanged total cost and increasing cost per counted hour." width="960" height="350" loading="lazy" decoding="async" style="max-width:100%;height:auto"><figcaption>The same cost is divided by progressively narrower capacity denominators.</figcaption></figure>

## Reconcile accounting with physical evidence

Slurm's [sacct reference](https://slurm.schedmd.com/sacct.html) documents accounting records for jobs and steps with configurable output fields. Accounting configuration and permissions affect coverage. Collect approved job-level records with elapsed time, allocated trackable resources, account and job state; exclude duplicated step-level resource accounting where computing allocation totals. Correlate allocations with admission windows, excluded hardware, physical inventory and outcomes. Job state alone cannot determine scientific correctness; attach the applicable validation or service outcome. Suspensions, requeues and jobs crossing accounting-window boundaries require a declared attribution rule; label unknown periods.

Prevent double counting if a whole accelerator and a partition of that accelerator appear together, and do not treat mixed accelerator-hours as equivalent without benchmark evidence. An accelerator operating concurrently across tenants is not several independently purchased physical GPUs.

## Compare placement options on equal terms

For a cloud quote include the actual billable scope, billed idle capacity, attached storage, network/data movement and service commitments. For owned hardware include the opportunity cost of spare and withheld capacity under an agreed accounting policy. Keep low-, base- and high-eligibility scenarios; for each, compute all three hours and the actual useful output. Validate full workload behavior with [inference service-class goodput](/writing/audit-inference-goodput-by-service-class/) or [scientific pipeline acceptance](/writing/accept-scientific-pipelines-by-completed-volumes/). The cost model does not certify either platform.

The tool is a transparent denominator check; it does not estimate unprovided prices, utilization, future depreciation, energy tariffs or cloud charges. A purchasing decision should use real quotations and representative accepted-work measurements, alongside the technical capacity and failure-domain requirements.

[More in the HPC engineering field library](/guides/engineering-field-library/#acceptance).
