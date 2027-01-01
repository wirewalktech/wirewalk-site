---
layout: post
title: "COMSOL transient output: reduce stored fields without losing event resolution"
seo_title: "COMSOL Time-Dependent Solver Output Storage and Accuracy Qualification"
description: "Test COMSOL 6.3 transient output cadence, accepted time steps, interpolation, probe peaks, and result storage cost before scaling simulation jobs."
summary: "Separate integration accuracy from stored field cadence and prove that a smaller MPH result preserves the engineering quantities the analyst needs."
date: "2027-01-01T11:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/comsol-transient-output-storage-accuracy/
tags: [COMSOL, HPC, Transient Analysis, Time Stepping, Storage, Numerical Accuracy]
content_type: How-to
domain: HPC application performance
application: COMSOL Multiphysics
app_family: commercial-simulation
---

For a long time-dependent COMSOL simulation, the amount of data retained at the result stage can dominate scratch and project storage. But thinning recorded solution fields is not the same thing as improving the time integration algorithm. A smaller MPH file can conceal a short-lived temperature, current, displacement or pressure excursion needed for the design decision.

COMSOL Multiphysics 6.3 documents separate controls for stored time samples and the time integrator in the [Time-Dependent Solver reference](https://doc.comsol.com/6.3/doc/com.comsol.help.comsol/comsol_ref_solver.36.136.html). In particular, storing sampled or interpolated results does not by itself mean those points are the integrator's actual accepted steps. This is a documentation-based procedure for a licensed staging installation, not a measured COMSOL benchmark. A small offline time-sampling fixture was run locally on January 1, 2027; COMSOL itself was not available.

## Design the scientific acceptance reference

Choose a verified fixed-mesh transient structural or thermal model with a short-duration forcing or heat-input event and known quantities to preserve: peak deflection or temperature, time of peak, integral response and an agreed terminal state. The event must have physically defined start and stop times. Keep mesh, equations, material properties, initial state, solver tolerances, output variable selections, CPU layout and scratch mount unchanged.

First make a sufficiently resolved reference. Inspect the BDF or other actual time integration method and time-step selection controls. For this procedure use adaptive BDF where appropriate, set a physical maximum step constraint if needed to resolve the forcing, and compare with tighter tolerances and/or a finer maximum step on a manageable model until the engineering quantities stabilize within the discipline's approved error budget. Do not assume that solver convergence, more stored snapshots or a BDF order change proves time convergence. Other methods and coupled or event-driven physics require their own convergence and event treatment.

Here is a sampling-only model illustrating why a single final state is weak evidence. The pulse is analytic, not a COMSOL result.

```python
def pulse(t):
    return max(0.0,1-abs(t-.45)/.04)
fine = [round(i/1000,3) for i in range(1001)]
coarse = [i/10 for i in range(11)]
assert max(map(pulse,fine)) == 1
assert max(map(pulse,coarse)) == 0
print("Pulse maxima on 1ms and 100ms grids:",
      max(map(pulse,fine)),max(map(pulse,coarse)))
```

Executed locally:

```text
Pulse maxima on 1ms and 100ms grids: 1.0 0.0
```

This deliberately constructed pulse demonstrates missing a maximum at sample times. It says nothing about COMSOL's numerical interpolation accuracy or its adaptive integration resolution.

## Change storage controls without confusing them with time stepping

In Model Builder, copy the accepted Time Dependent study into a separate model file or make controlled copies of the original MPH file. Use Study > Solver Configurations > Solution > Time-Dependent Solver (the precise node labels depend on the generated solver). Use Show Default Solver if needed to inspect the existing study; avoid resetting unrelated customized solver settings.

In the General section, the `Times to store` setting can retain solutions evaluated at requested output times, select representative accepted solver steps near requested times, or save the actual accepted steps with a specified thinning interval. Independently, the time stepping controls determine how output times influence integration when using a compatible method. For BDF, `Free` does not select steps by the requested output times, while `Intermediate` and `Strict` impose stronger conditions on the time grid. Inspect those settings and the treatment of final-time interpolation before making comparisons. The stored grid may change which output is available to later dependent studies or postprocessing.

Start with this matrix:

| Candidate | Time integration | Field storage |
| --- | --- | --- |
| R | Converged adaptive reference | Actual accepted step values, every step |
| S | Same method/tolerances/maximum step | Actual accepted step values, every third step |
| I | Same adaptive configuration; compatible Free selection | Requested regular output grid, interpolated |
| T | Strict selection on a chosen output grid | Separate time-grid sensitivity trial |

R, S and I isolate the output policy as far as the chosen method allows. Confirm the solver histories because different output options and configuration changes may still interact with execution, final-time processing or dependent studies. T is deliberately not a pure storage comparison: it can add integration work. Keep a high-rate scalar quantity-of-interest probe or another validated instrumentation method in every candidate where supported, with its own resolution checked against R. The [COMSOL 6.3 battery example](https://doc.comsol.com/6.3/doc/com.comsol.help.models.battery.li_air_battery_1d/li_air_battery_1d.html) demonstrates retaining every third accepted time step to reduce result size; the suitability of that thinning is model-specific.

## Record both engineering and infrastructure costs

Use separate run directories, the same scratch placement, the same set of saved physics variables and the same final save/export operation. Measure elapsed computation, time to save/export, final MPH size, maximum scratch usage, site-provided peak memory and accepted-step/iteration histories when available. Verify that a smaller MPH can reopen and contains the data needed by downstream design or visualization. Compare export operations using the same target format and same scientific quantities. No destructive production filesystem command is needed.

For a simplified bound, retaining n scalar degrees of freedom as 64-bit floating values at k snapshots costs approximately 8nk bytes just for raw fields. One million values at 200 snapshots is about 1.6 GB of raw quantities; 20 snapshots is about 160 MB. These modeled payloads exclude mesh, metadata, time integrator state, extra fields, compression, duplicate arrays and file overhead. Actual solver memory and MPH storage must be measured independently. Less storage alone does not establish less computation or lower peak memory.

At common physical times, compare agreed displacements, temperatures, stresses away from singularities, or other relevant measures. Use a high-resolution reference to validate each quantity's time-of-peak and cumulative value. Define tolerances before running; compare over the interval containing the forcing and recovery, not solely at end time. Validate field-level diagnostics that cannot be recovered from simple scalar probes. If downstream inspection requires the full field at a peak found after thinning, keep dense field data in the event window or rerun with the required schedule. Do not reconstruct absent field states as measured data.

Accept a lower-storage configuration only after these gates pass and reduced bytes or save time are supported by the actual test. Rollback by reopening the archived dense-storage model, restoring its study settings and rerunning the acceptance case. Cross-node scaling or simultaneous sweep jobs require separate qualification: see [COMSOL cluster parametric sweeps](/writing/comsol-cluster-parametric-sweep/) and [COMSOL Solid Mechanics iterative multigrid](/writing/comsol-solid-mechanics-iterative-multigrid-validation/) for different bottlenecks. Reducing the retained files can avoid unnecessary storage procurement, but only if the scientific inspection contract survives.

Sources checked January 1, 2027: [Time-Dependent Solver, COMSOL 6.3](https://doc.comsol.com/6.3/doc/com.comsol.help.comsol/comsol_ref_solver.36.136.html), [COMSOL 6.3 transient bracket tutorial](https://doc.comsol.com/6.3/doc/com.comsol.help.models.sme.bracket_transient/models.sme.bracket_transient.pdf), and [COMSOL 6.3 battery model guidance](https://doc.comsol.com/6.3/doc/com.comsol.help.models.battery.li_air_battery_1d/li_air_battery_1d.html).
