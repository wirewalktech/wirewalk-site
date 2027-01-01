---
layout: resource
title: HPC acceptance release planner
seo_title: HPC Cluster Acceptance Release Planner and Dependency Register
description: Download an offline HPC acceptance gate planner to flag failed, unrun, unreviewed and dependent tests before releasing a cluster or GPU deployment phase.
parent_url: /guides/cluster-acceptance/
parent_title: Cluster acceptance
nav_section: guides
eyebrow: Downloadable procurement and acceptance tool
permalink: /guides/acceptance-release-planner/
---

A cluster can pass a solver test on a small allocation and still be unready for operational handover. The contract may require accepted fabric placement, checkpoint restart, or reviewed inventory evidence first. Record these prerequisites explicitly instead of inferring readiness from a percentage of passed tests.

Download the **[offline acceptance release planner (Python)](/assets/lab-tools/acceptance-release-planner.py)** and its **[synthetic JSON register](/assets/lab-tools/acceptance-release-planner-fixture.json)**. They use the Python 3.9+ standard library and are available under the [MIT license](/assets/lab-tools/LICENSE.txt). No cluster access, network connection, third-party account or spreadsheet service is required.

## Define acceptance gates before testing

Agree the scope, owners, versioned criteria, hardware identities, test configurations, evidence retention and sign-off process before evaluating a supplier's results. Use the [benchmark run record](/assets/lab-tools/benchmark-manifest.json) and [acceptance checklist](/assets/lab-tools/acceptance-checklist.csv) to collect the underlying evidence.

Each gate in the register has six fields:

| Field | Required meaning |
| --- | --- |
| `id` | Unique stable identifier. Lowercase letters, digits and hyphens; begin with a letter. |
| `purpose` | Written test objective. |
| `depends_on` | IDs of gates that must clear first. |
| `result` | `pass`, `fail`, or `not_run`, based on the agreed test criterion. |
| `evidence` | Reference to the associated evidence record; blank for an unrun test. |
| `reviewed` | True only after the responsible reviewer has examined the underlying evidence; otherwise false. |

Avoid identifiers containing customer names, addresses, internal hostnames or credentials. The script performs local reads and emits JSON to standard output. It does not inspect or transmit evidence files. Do not upload confidential registers to Wirewalk.

## Test the handover sequence

Consider five gates: inventory, fabric paths, storage restart, distributed solver and handover. Inventory is prerequisite to both fabric and storage; both must clear before the solver; the solver must clear before handover. This dependency structure lets a team preserve an individual result without accidentally releasing downstream capacity.

Download both files to a working directory and run:

```bash
python3 acceptance-release-planner.py acceptance-release-planner-fixture.json
```

The supplied register is intentionally synthetic. The procedure was exercised locally against its declarations, not a physical cluster. Of the five gates, the planner identifies one ready and four held. Fabric paths fail; the storage result has not been reviewed. The solver and handover have not been run. Handover therefore lists four blocking gates, including its transitive dependencies.

- Exit 0: every declared mandatory gate is ready.
- Exit 1: one or more declared gates are on hold; examine direct and inherited blockers.
- Exit 2: the register is malformed or invalid, including unknown dependencies, duplicate IDs or cycles.

This is not a weighted score. A reported pass does not clear a failed predecessor. The JSON output retains the result declaration, release state, direct blockers and inherited blockers for each gate so the project team can distinguish a failed test from a downstream test waiting for a prerequisite.

## Release and retest responsibly

After correcting a defect, preserve previous evidence as part of the historical record. Identify affected gates using dependencies and invalidate any prior results whose assumptions no longer hold. Repeat changed tests under the agreed criteria; do not flip a failed result solely to enable handover. When a test's reviewed evidence is actually accepted, update the evidence reference, result and review field in a new version of the register. Re-run the planner until the intended release scope clears. Never mark an unrun gate as passed because a downstream test happened to succeed.

The planner checks declarations and a dependency graph, not the accuracy, authenticity, timeliness or completeness of the referenced results. It does not authorize contractual acceptance, certify equipment or determine whether every necessary gate was included. Real commissioning requires the supplier and buyer's agreed test plan and independent review.

**Related resources:** [Cluster acceptance guide](/guides/cluster-acceptance/) · [Evidence manifests](/writing/deliver-hpc-acceptance-evidence-manifest/) · [GPU fleet sampling](/writing/plan-gpu-fleet-acceptance-sampling/) · [HPC engineering field library](/guides/engineering-field-library/).
