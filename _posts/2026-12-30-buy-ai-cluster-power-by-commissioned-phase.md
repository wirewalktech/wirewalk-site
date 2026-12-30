---
layout: post
title: "Buy AI cluster power by commissioned phase"
seo_title: "AI Data Center Power Acceptance and Commissioned IT Capacity"
description: "Wirewalk Analysis sets out how to tie utility service, cooling and workload acceptance to each phase of an AI cluster purchase."
summary: "Require a reconciled power ledger and a workload acceptance gate before a project counts a phase as schedulable."
date: "2026-12-30T07:58:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/buy-ai-cluster-power-by-commissioned-phase/
tags: [HPC, Data Centers, Power, GPUs, Procurement]
content_type: Opinion
domain: AI infrastructure commissioning
---

**Opinion.** Write the acceptance schedule for each energized AI cluster phase before agreeing to its accelerator delivery schedule. A generation opportunity, a transmission study, contracted utility service, and sustained IT load at the rack are different milestones. Put an owner, date, measurement boundary and acceptance document next to each one.

## Read the categories behind the headline

Tata Power's [December 30 disclosure](https://www.tatapower.com/news-and-media/media-releases/tata-power-poised-to-enter-2027-with-3-8-gw-data-centre-opportunity-pipeline-supporting-india-ai-and-digital-growth) describes about 3.8 GW of data center opportunities. Its buckets are approximately 430 MW of distribution load, 1,236 MW of transmission-linked opportunities and 2,150 MW of green generation. The [October release](https://www.tatapower.com/news-and-media/media-releases/tata-power-advances-2-8-gw-data-centre-opportunity-pipeline-across-18-leading-blue-chip-data-centre-players-supporting-india-s-ai-and-digital-growth) listed the same distribution and transmission figures and 1,150 MW in green energy. The disclosed increase was in the generation bucket. The timing, utility service conditions and commissioned IT load for individual sites are not established by either total. See the [Tata Power item in Signal](/signal/2026-12-28/#hpc-ai-news-tata-power-reports-a-3-8-gw-data-center-opportunity-pipeline).

In a different market, [PJM's December 29 planning review](https://insidelines.pjm.com/2026-in-review-planning-advances-solutions-for-addressing-reliability/) says it expects roughly 4 GW of new generation in 2026 and describes efforts to refine large-load forecasts. Its [December 22 capacity auction report](https://insidelines.pjm.com/pjm-capacity-auction-underscores-urgent-need-for-new-electricity-supply/) reports a 16,313 MW gap to the requirement for the 2029/30 delivery year. That is a regional resource-adequacy measure. A project still needs its own service agreement and evidence of delivery at the point of connection. See the [PJM item in Signal](/signal/2026-12-28/#hpc-ai-news-pjm-reviews-grid-lead-times-and-capacity-gaps-as-data-center-load-grows).

## Reconcile capacity at the operating boundary

| Gate | Evidence to retain |
|---|---|
| Utility service | Service point, service start, firm and interruptible limits, relevant dependencies, and terms for any required curtailment. |
| Facility and cooling | Commissioned usable IT capacity for the phase, measurement location, ambient and redundancy assumptions, and approved recovery procedures. |
| IT deployment | Measured workload draw for the rack group, host and network/storage loads, the scheduler inventory, and supported equipment states. |
| Workload acceptance | Sustained application goodput, queue and placement limits, checkpoint/restart behavior, and agreed lost-work and recovery thresholds. |

For illustration, 12 MW available at the facility boundary and a measured facility-to-IT power ratio of 1.2 would permit 10 MW at the IT boundary under those assumed conditions. If the accepted cooling envelope during the required redundancy state is 9 MW and the commissioned rack group supports 8 MW, plan against 8 MW and reserve part of it for host, fabric and storage loads inside the same IT boundary. These numbers are arithmetic for a hypothetical phase. Use the actual site envelope across load and seasonal conditions in a procurement decision.

HPE's [AMD Helios QuickSpecs](https://www.hpe.com/int/en/collaterals/collateral.a50014674enw.html) illustrate the boundary at rack scale. The vendor lists 245 kW at the DC busbar and 256 kW at the AC input, and an approximately 89% liquid heat share. Its six QFX5252 dual-switch trays are part of the UALoE scale-up configuration. Those are documented design values for the named system. Request the installed configuration and measure AC draw and heat rejection during the accepted workload before applying the values to a facility phase.

## Make the operating envelope testable

Commission an agreed representative workload in a designated test environment with the storage and network activity expected during the phase. Record delivered job throughput and power at the agreed boundaries, using aligned sampling windows. Measure checkpoint completion and time to resume under the agreed reduced allocation. Use a controlled scheduler cap or a facility-operator-approved rehearsal for a reduced-power case. Do not test by interrupting live electrical or cooling infrastructure.

Attach the signed evidence and unresolved dependencies to the next equipment release. Acceptance should state what can be dispatched today, what a contingency removes, and whether the required job completions survive that change. The [cluster acceptance guide](/guides/cluster-acceptance/) covers the wider acceptance process, and the [rack-level power analysis](/writing/buy-useful-work-under-the-rack-power-envelope/) covers useful work and energy measurement after commissioning.
