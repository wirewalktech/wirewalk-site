---
layout: post
title: "LS-DYNA explicit mass scaling: qualify time-step gains against dynamic accuracy"
seo_title: "LS-DYNA Explicit Mass Scaling and Time Step Accuracy Benchmark"
description: "Evaluate LS-DYNA explicit DT2MS mass scaling, element time-step constraints, per-part added mass, response fidelity and core-hours per accepted solution."
summary: "Distinguish algorithmic cycle reduction from MPP scaling and reject speedup that changes inertia, contact response or required engineering quantities."
date: "2027-01-01T11:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ls-dyna-explicit-mass-scaling-accuracy-cost/
tags: [LS-DYNA, Explicit Dynamics, HPC, Mass Scaling, Finite Elements, MPP, Numerical Accuracy]
content_type: How-to
domain: HPC application performance
application: Ansys LS-DYNA
app_family: commercial-simulation
---

The minimum stable time step in an explicit LS-DYNA calculation may be controlled by a few small or stiff elements. Faster CPUs or additional MPP ranks can reduce cost per cycle, but not necessarily the number of cycles required to reach the specified physical end time. A mass-scaling experiment asks a different question: can fewer explicit increments reproduce the engineering response without unacceptable changes to inertia and dynamic behavior?

Ansys describes conventional mass scaling using a negative DT2MS value on the `*CONTROL_TIMESTEP` keyword in its [R11 Keyword Manual, Volume I, CONTROL_TIMESTEP](https://lsdyna.ansys.com/wp-content/uploads/2025/02/LS-DYNA_Manual_Volume_I_R11.pdf#page=1512) and discusses mass effects in section 14.1 of its [2024 R2 implicit guideline](https://lsdyna.ansys.com/wp-content/uploads/2024/09/Ansys_LS-DYNA_implicit_guideline_2024R2.pdf#page=104). Those historical references establish the method, not its current release behavior; retrieval of the 2026 revision was unavailable during final editorial review. No Ansys solver or actual model was run here. Check the exact installed executable revision and matching keyword manual for supported controls before editing a deck. Do not infer that a particular vendor guide establishes license entitlement or compatibility for all binaries.

## Separate numerical acceleration from hardware scaling

Explicit integration has a stability limit dependent on stiffness, mass, damping, element dimensions and formulation. Conventional mass scaling increases inertia in selected portions of the model as required to reach a target time-step scale; it can change frequency, acceleration, impact impulse, wave propagation and contact behavior. Ansys emphasizes that allowable added mass depends on the problem. Do not adopt a universal percentage as an acceptance target.

For intuition only, a one-degree-of-freedom undamped oscillator with stiffness k and mass m has angular frequency sqrt(k/m). With constant stiffness and a modeled 21% mass increase, its frequency becomes 1/1.1 of its original value. This example neither models LS-DYNA's element-by-element mass scaling nor predicts an actual stable time step. It demonstrates an important tradeoff.

```python
from math import sqrt,isclose
k,m = 4.0,1.0
f_ratio = sqrt(k/(1.21*m))/sqrt(k/m)
assert isclose(f_ratio,1/1.1)
print(f"Frequency ratio after 21% mass increase: {f_ratio:.6f}")
```

Executed locally January 1, 2027:

```text
Frequency ratio after 21% mass increase: 0.909091
```

This is analytic arithmetic only. A small whole-model added-mass fraction can still matter if that mass is concentrated at a sensitive contact or component, so examine added mass by part and location.

## Build an admissible comparison

Use a licensed, isolated LS-DYNA staging allocation. Start with a validated engineering case that completes without mass scaling, with a fixed physical end time, meaningful dynamic quantities and a documented mesh. A small transient elastic impact or guided moving-component contact problem can be appropriate for the first fixture if the analyst already has a trustworthy reference. Do not change mesh, contact, density, material law, damping, loading, output schedule, CPU placement or MPP partition among candidates.

Retain the original input and includes and record all digests, time units, solver binary and precision, initial masses, constraints, and actual CPU assignment. In the input deck inspect the existing `*CONTROL_TIMESTEP` card including the time-step scale factor TSSFAC, DT2MS and any selective-mass-scaling controls. Preserve the rest of the card according to the installed keyword manual rather than reconstructing it from a generic example. Do not enable a second mass-scaling mechanism at the same time.

The initial unscaled run should establish the accepted time-step history, cycle count, limiting elements or parts when reported, total and component mass, and accurate response measures. Choose targets only after reading those quantities. For a conventional test, keep the relevant existing scaling option off in the reference and separately test a small negative DT2MS magnitude near the unscaled limiting-step regime, followed by a more ambitious magnitude approved by the analyst. Keep TSSFAC and other controls fixed. The actual integration target and achieved step depend on the keyword's version-specific semantics and the model; record the achieved values rather than equating DT2MS magnitude directly to the measured stable step.

| Trial | Variable changed | Required observation |
| --- | --- | --- |
| U | Mass scaling disabled | Accepted unscaled response, timing and limiting-step history |
| M1 | Conservative conventional mass-scaling target | Achieved cycle reduction, added mass by part, all QoI comparisons |
| M2 | Second larger target | Same checks and whether change is sensitive to scaling |
| P | Repeat one accepted policy on a different MPP layout | Performance per cycle, memory, file writes and correct result |

The magnitude and sign conventions of exact time-step fields must be checked against the installed manual. Selective mass scaling is not part of this matrix: the cited guidelines describe a different mass-matrix treatment that can introduce factorization cost. It warrants its own compatibility and numerical study.

## Gate on physical behavior and local mass data

Use `d3hsp`, `glstat` and `matsum` output (configure applicable database output requests in advance). The Ansys guideline identifies these files for tracking added mass, including by part. Inspect changes over time; record warnings and the location of affected parts. Keep output cadence sufficient to observe short-lived contact events and force peaks. Use existing validated postprocessing for the case and retain the same settings across U, M1 and M2. Reject unexplained changes to physical duration, time step, contact or erosion histories.

Quantities might include time and amplitude of peak contact force, impulse over a defined collision window, acceleration, residual displacement, rebound velocity, strain, plastic/internal energy and kinetic energy. Check equilibrium or the appropriate energy budget including external work and dissipative terms for the actual model; do not demand that kinetic energy remain small in a real impact where inertia is the phenomenon of interest. Inspect hourglass energy, solver warnings and penetration measures against the established model's engineering criteria. Use absolute and relative tolerance bounds selected *before* comparing results, and require physical-time alignment for histories. If added mass changes the engineering response significantly, reject the run even if the total added-mass percentage appears small.

Keep the unscaled solution available as truth reference for this numerical comparison, not a substitute for experimental validation. Mesh or material fidelity still needs the analyst's established calibration and verification process.

## Decide if compute capacity really increased

Separate total elapsed execution from initialization, solver integration, and output serialization. Record accepted cycle count and average integration time per cycle, plus core-hours, peak memory and scratch bytes. At matched layouts, fewer cycles can reduce total integration time while additional per-cycle overhead absorbs some of the apparent gain. Repeat matched runs in the staging allocation when possible and report variation, not a single best run. At different MPP process counts, hold the accepted mass-scaling setting fixed so the changed cycle count is not misattributed to faster networking.

Use cost per scientifically accepted result as the procurement metric. If M1 or M2 fails numerical gates, the measured cycle reduction is not usable capacity. Consider model refinement at the actual limiting elements only with a separate mesh and accuracy study, or keep the original unscaled validated setup. Rollback by restoring the untouched input and comparing to U; no shared solver preferences or production job schedules need changing.

[LS-DYNA MPP decomposition scaling](/writing/ls-dyna-mpp-decomposition-scaling/) covers parallel assignment rather than time integration. [CPU energy per valid result](/writing/hpc-cpu-rapl-energy-per-valid-result/) offers a complementary energy accounting framework subject to the same scientific acceptance gate.

Primary references reviewed January 1, 2027: [LS-DYNA R11 Keyword Manual, Volume I](https://lsdyna.ansys.com/wp-content/uploads/2025/02/LS-DYNA_Manual_Volume_I_R11.pdf#page=1512) and [Ansys LS-DYNA Implicit Guideline 2024 R2, section 14.1](https://lsdyna.ansys.com/wp-content/uploads/2024/09/Ansys_LS-DYNA_implicit_guideline_2024R2.pdf#page=104).
