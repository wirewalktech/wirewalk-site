---
layout: post
title: "Share HPC allocation budgets and keep placement specific"
seo_title: "Federated HPC Allocations: Credits, Placement and Accounting"
description: "Wirewalk Analysis proposes separate allocation, placement and result records for research compute federations, with criteria for accounting, portability and recovery."
summary: "A common budget can make national research computing easier to use. The broker still needs resource-specific eligibility, queue and data placement evidence."
date: "2026-12-27T07:59:00-05:00"
category: Wirewalk Analysis
author: Wirewalk Analysis
author_url: /signal/
permalink: /writing/share-hpc-allocation-budgets-keep-placement-specific/
tags: [HPC, Scheduling, Scientific Computing, Procurement, Storage]
content_type: Opinion
domain: Federated scientific computing
---

**Opinion.** A research federation should let a project exchange an allocation budget across facilities and preserve the native units behind each charge. Which facility can run a job, and at what cost in elapsed time and lost work, is a separate decision. Put those two decisions in separate interfaces and make both auditable. Otherwise a team can spend its budget correctly and still miss the scientific deadline.

## What is on the table in Japan and China

Japan's ministry of education and science has opened an [HPCI operations solicitation](https://www.mext.go.jp/b_menu/boshu/detail/mext_00594.html) for the Fugaku-centered infrastructure. It calls for exploring common units of use and settlement, expanding paid use and developing resource allocation for work spanning institutions. The solicitation describes work to undertake and lists an April 2027 target start. The existing federation connects university computing and storage systems over high-speed networks. The notice gives no exchange rate, scheduler mechanism or inter-site collective benchmark. See [Wirewalk Signal's Japan coverage](/signal/2026-12-21/#hpc-ai-news-japan-seeks-common-settlement-units-for-its-hpci-research-federation).

The [Chinese Academy of Sciences](https://www.cas.cn/yx/202612/t20261225_5127408.shtml) separately reported the construction kickoff for a research-sector interoperability node involving 17 institutions. These refer to separate initiatives at different stages. Both give architects reason to ask what a federation guarantees at submission time and what remains the responsibility of each facility. See the [construction report in Signal](/signal/2026-12-21/#hpc-ai-news-china-starts-construction-of-a-national-scientific-computing-interoperability-hub).

The U.S. [ACCESS exchange calculator](https://allocations.access-ci.org/exchange_calculator) shows one way to separate these concepts. Groups exchange project credits for resource-specific allocations. Providers can approve, modify or decline an exchange based on fit or capacity. [NERSC's resource usage policy](https://docs.nersc.gov/policies/resource-usage/) also illustrates why native units matter. Perlmutter CPU and GPU node-hours draw from separate pools. Those policies describe their respective programs. They do not specify how Japan's future settlement would work.

## Specify three records that can be reconciled

| Record | What architects should require | What operations can verify |
|---|---|---|
| Allocation | Project, provider, native meter and quantity, conversion-table version, debit and adjustment reason | Recompute the charge after a rate update and reproduce the original invoice using the rate effective at acceptance. |
| Placement | Eligible hardware and software, data location, site queue and reservation limits, compatible restart points and topology | Reject incompatible sites before comparing offers. Retain the reasons for a placement decision and the assumptions behind its estimated completion time. |
| Result | Workload identifier, attempt, output validation, durable publication and dataset version | Reconcile retries and duplicate responses against one accepted result. Preserve the physical usage of failed attempts even when policy credits the user. |

For a modeled example, 4 accelerators used for 6 hours at 2 credits per accelerator-hour consume 48 credits. A second site using 8 accelerators for 3 hours at 3 credits per accelerator-hour consumes 72 credits. Both use 24 accelerator-hours. The first site could finish later if there is a long queue or a dataset transfer. The two prices reveal nothing about numerical equivalence, memory capacity or topology. Each site needs a workload-specific eligibility check and explicit queue, staging, execution and validation estimates. These figures are arithmetic, with no cluster measurement implied.

## Test failure and replay before opening the federation

Use an approved test dataset and at least two systems with different production-like constraints. Start with a site-local baseline for each system. Then submit separately movable jobs, a workflow with a staged intermediate and a retry from a compatible checkpoint. Record queue-to-validated-output time, staging bytes, native metered use, credits debited and the final output comparison. Test delayed accounting events, arrival out of order, loss of access to a transfer endpoint and a requested target whose software stack is ineligible. Run these tests in an isolated commissioning environment with synthetic or approved inputs.

Require an idempotent attempt identifier in the accounting feed and define how the charge is finalized. A retry after a failed response can mean the first submission actually ran. Rejecting double debit requires matching the authoritative execution record to the settlement record. If a site becomes unavailable, stop routing eligible work there, reconcile outstanding records and resume from the last valid output or compatible checkpoint. A cross-site tightly coupled MPI job needs a separate proof of latency, throughput and failure behavior.

Put the conversion table, per-site eligibility rules, recovery exercise results and escalation owners into the procurement evidence package. Adopt new providers only after operators can name which workloads can move, reproduce the debit and explain which retry produced the accepted output. Related operator references are in the [distributed jobs guide](/guides/distributed-jobs/), [checkpoint portability guide](/writing/pytorch-reshard-checkpoint-portability/) and [cluster acceptance evidence manifest](/writing/deliver-hpc-acceptance-evidence-manifest/).
