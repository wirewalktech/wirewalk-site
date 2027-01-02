---
layout: resource
title: "HPC acceptance scope coverage gate"
seo_title: "HPC Acceptance Scope Coverage Gate: Exact Workload and Hardware Test Roster"
description: "Audit a frozen matrix of workload, hardware cohort, degraded scenario and platform revision against reviewed HPC acceptance run identities."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable acceptance tool
permalink: /guides/acceptance-scope-coverage/
---

A procurement team can receive a large collection of fast benchmarks and still have no evidence for a particular workload on a replacement node cohort in a degraded fabric configuration. A completion percentage calculated across dissimilar runs hides that gap. This original, offline method screens whether **every predeclared run in every required test cell** was reported with passing status and approved review. It is a coverage contract, not a performance benchmark or a statistical sampling method.

Download the [Python coverage gate](/assets/lab-tools/acceptance-scope-coverage.py) and [synthetic JSON register](/assets/lab-tools/acceptance-scope-fixture.json), under the [MIT license](/assets/lab-tools/LICENSE.txt). The script uses local Python 3.9+ standard-library APIs only. It does not collect cluster data, open evidence references, initiate jobs, or communicate over the network.

## Freeze the test roster before measurements

For each decision, record separate cells with these four identifying fields:

| Field | Acceptance boundary |
| --- | --- |
| `workload` | Input and correctness contract, such as fixed solver mesh, tolerance and step count |
| `cohort` | Hardware/firmware or topology group, including mixed generations where in scope |
| `scenario` | Normal operation or an independently authorized degraded-mode state |
| `revision` | Immutable workload and platform release identifier that resolves to the signed inventory |

Approve the required repetitions in each cell *before* starting and assign unique run IDs across the campaign. A failed repetition must remain visible; do not add substitute successes after looking at the outcomes. If the contract allows a remediation round, archive the original roster and results and preregister a separate campaign revision. Record actual workload, placement, version and correctness evidence for each run using the [HPC acceptance evidence manifest](/writing/deliver-hpc-acceptance-evidence-manifest/). Test only on an approved staging allocation with a reviewed safety procedure; the tool itself neither performs nor authorizes degraded-mode testing.

Each observation repeats the exact cell identity and run ID, plus declared `status` (`pass`, `fail`, `invalid`, `withheld`), independent review state (`approved`, `pending`, `rejected`) and an opaque local evidence reference. The reviewer must verify against retained raw evidence before entering approval. Use nonconfidential IDs, never customer names, personal data or tokens. Keep the local register and evidence private.

## Work through a known-answer register

In a private directory containing both downloads:

```bash
python3 acceptance-scope-coverage.py acceptance-scope-fixture.json
```

The actual isolated local exercise printed the following synthetic declaration audit (exit 1):

```json
{
  "accepted_runs": 2,
  "campaign": "synthetic-campaign",
  "cells": {
    "solver-a-degraded": {
      "accepted": 0,
      "blockers": {
        "r03": "pass/pending",
        "r04": "missing"
      },
      "required": 2
    },
    "solver-a-normal": {
      "accepted": 2,
      "blockers": {},
      "required": 2
    }
  },
  "decision": "HOLD",
  "required_runs": 4,
  "schema": "wirewalk-scope-coverage-v1"
}
```

The normal cell has all its required declarations; the degraded cell has neither an approved pass for r03 nor a record for r04. Do not average these into a release score. A fourth run on the normal cohort or a different revision cannot fill either gap. Exit 0 means the declared roster is complete and all entries are approved passes; exit 1 means the well-formed roster contains a blocker; exit 2 rejects malformed input, duplicate identifiers, duplicate scope cells, unplanned results or mismatched scope identity. Do not interpret exit 2 as release permission. Twelve deterministic local tests passed on January 1, 2027, covering the known-answer register, complete roster, failed and rejected results, invalid/withheld states, wrong scope, duplicates, unexpected run, empty roster and missing evidence.

## Use the result in an acceptance decision

1. Preserve the reviewed original roster and integrate results without mutating its scope. If a required configuration was never exercised, schedule that test instead of narrowing the scope retrospectively.
2. Obtain scientific correctness and operational safety evidence independently of this tool. An approved declaration is not proof that a command executed, a result is correct, repetitions are independent, or an evidence file exists.
3. Check transferred evidence bytes with [benchmark evidence integrity](/guides/benchmark-evidence-integrity/); use a controlled signed/immutable inventory to establish provenance separately.
4. Apply workload-specific correctness, tail-latency, throughput and cost gates to the actual accepted comparisons. Use [paired performance margin](/guides/paired-performance-margin-gate/) only on applicable, independently sampled matched blocks; this coverage checker does not calculate a confidence bound.
5. Connect the roster result to the release dependency graph in the [acceptance release planner](/guides/acceptance-release-planner/), retaining safe rollout, rollback, and authorized operator and reviewer signoffs.

This is a deliberately conservative workflow for mandatory cells, not a replacement for risk-based sampling. It screens entered declarations only, does not authenticate approvals, does not reject reused opaque evidence references, cannot establish whether the roster itself covers all real risks, and has no authority to release a cluster. No production cluster, physical failure case or measured benchmark was exercised to create this resource.

**Related:** [Reference library](/library/) · [HPC applications](/applications/) · [HPC engineering field library](/guides/engineering-field-library/).

For a fixed-sample reliability trial design, use the separate [HPC failure probability confidence gate](/guides/failure-risk-gate/) after verifying that the observation unit and scenario-specific evidence satisfy the required assumptions.
