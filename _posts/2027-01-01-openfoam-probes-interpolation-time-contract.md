---
layout: post
title: "OpenFOAM: validate probe interpolation and sampling times before parallelizing transient CFD"
seo_title: "OpenFOAM v2312 Probe Interpolation and Time Sampling Validation"
description: "Qualify OpenFOAM point probes across MPI decomposition changes, field interpolation schemes, adaptive timesteps and offline re-sampling."
summary: "Treat the coordinates, interpolation algorithm, timestamp roster and sampling validity as scientific outputs rather than incidental post-processing."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/openfoam-probes-interpolation-time-contract/
tags: [OpenFOAM, CFD, MPI, Post-processing, Storage, Benchmarking]
content_type: How-to
domain: HPC application performance
application: OpenFOAM
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, storage, observability]
---

In a transient CFD experiment, replacing a high-frequency full-field dump with targeted probes can substantially change the amount of data the storage system must write. It also changes the observable. A probe in a different cell, a different interpolation scheme, a missing output time or a point shifted outside the valid mesh may yield a believable time series that no longer represents the agreed measurement. The optimization should be accepted on scientific evidence and measured I/O cost, not by output size alone.

This runbook is scoped to OpenCFD OpenFOAM v2312, fixed geometry and internal fluid-domain points. The [probes function object documentation](https://doc.openfoam.com/2312/tools/post-processing/function-objects/sampling/probes/), [v2312 function-object usage](https://doc.openfoam.com/2312/tools/post-processing/function-objects/) and [postProcess utility](https://doc.openfoam.com/2312/tools/post-processing/utilities/postProcess/) describe configuration and invocation. The [v2312 probes implementation](https://api.openfoam.com/2312/probes_8C_source.html) confirms configuration names and defaults. Consulted January 1, 2027. No OpenFOAM solve or physical cluster benchmark was executed here. The local synthetic table check tests one acceptance invariant independent of the solver.

## Establish the measurement contract

Choose an accepted, stable transient test case with a characteristic time scale appropriate to its physics. Preserve the mesh, initial fields, boundary conditions, turbulence model, discretization, precision, time controls and application binary. Make the coordinate origin, axis convention and physical dimensions part of the experimental record. Choose off-interface, interior sampling locations that are separated from walls and cell-boundary ties by a documented geometric margin.

Use a trusted mesh visualization or geometry query before running the benchmark. Identify two or more locations: an interior location with a known analytic or independently estimated field, one in a resolved gradient, and optionally an interior location near a future decomposition boundary. Do not substitute a coordinate guessed from mesh indices; decomposition changes local cell IDs.

In a manufactured-solution case choose an independent linear or otherwise known field, and calculate the expected coordinate-based value from the analytic expression. An existing validated production-like simulation can instead use dense full-field snapshots as the basis for a separate reference analysis, but that comparison is limited by the interpolation method and resolution of the reference. Dense snapshots do not prove the underlying physics are correct.

Record the field names, vector component order, data units, sampling cadence, location order, excluded warm-up interval and missing-sample policy. In particular, pressure in incompressible solvers can be a kinematic-pressure quantity rather than pressure in pascals; verify dimensions against the actual case rather than labelling the series by habit.

## Configure explicitly and keep the first comparison small

The v2312 probes object accepts a list of spatial locations, the fields to sample and an interpolation method. Its documented default `cell` uses the value of the containing cell; `cellPoint` constructs an interpolated value using cell-centre and point information. These are different numerical observables even on the same mesh. Neither promises agreement with unresolved gradients or wall values.

The following is a proposed block to add to an existing copied `system/controlDict` under `functions`; the coordinates are arbitrary interior candidates, not suitable for every mesh. Select actual points in the experiment geometry first. Keep the original function objects unless deliberately changing them for the test.

```text
probesContract
{
    type                probes;
    libs                (sampling);
    probeLocations
    (
        (0.25 0.25 0.25)
        (0.75 0.25 0.25)
    );
    fields              (p U);
    interpolationScheme cell;
    fixedLocations      true;
    includeOutOfBounds  true;
    sampleOnExecute     false;
    writeControl        timeStep;
    writeInterval       5;
}
```

With the stated fixed-geometry scope `fixedLocations` is reasonable. A moving mesh needs separate qualification of how points are located and how coordinates change. Keeping `includeOutOfBounds` enabled is useful diagnostically, but do not assume all resulting placeholder values are valid numeric CFD data; reject missing or invalid sites explicitly. Verify the exact output for an intentionally invalid point in a disposable test, not a production calculation.

Here, writing every five time steps is a deliberate step-based experiment, not sampling at uniform physical times when timesteps are adaptive. If the scientific analysis assumes uniform physical sampling, design the time controller and cadence jointly, and inspect actual timestamps. Merely setting a run-time control does not justify assuming the desired physical sample roster is present, especially if the integration steps overshoot requested instants. Repeat the interpolation study at fixed discretization first; do not combine changing mesh or time integration with changing probe settings.

## Compare serial, parallel and offline paths

For a tiny accepted copied case, retain a dense field-write reference over the test interval. Run a one-process baseline with the probe and compare the accepted solver output. Then create a separate scratch copy, provide a valid `decomposeParDict` for the planned rank count and repeat under the approved launcher. On a v2312 environment for a prepared incompressible transient case using `pimpleFoam`, the proposed commands are:

```bash
# One authorized serial allocation, inside a clean serial case:
pimpleFoam > solve.log 2>&1

# In a different clean case with numberOfSubdomains 4:
decomposePar > decompose.log 2>&1
mpirun -np 4 pimpleFoam -parallel > solve.log 2>&1
```

Use the actual application chosen by the case's validated workflow, not `pimpleFoam` for every solver. Reserve four cores for the second test and confirm it is not a shared production case. Do not use an overwrite flag on existing processor directories. Keep original case inputs separate from produced results. Change decomposition again in a separate directory to exercise ownership changes for selected interior points. When an accepted coordinate is reproducibly well within a cell, the serial and parallel point assignment should be compared against the same physical position; a point on a boundary tie is not a good first test.

For the offline path, operate on the serial case copy that contains stored fields. With only the intended probes configured in this separate serial copy, insert the documented `readFields` object before the probe in the `functions` dictionary to load the needed stored fields:

```text
readProbeInputs
{
    type readFields;
    libs (fieldFunctionObjects);
    fields (p U);
}
```

Then execute the documented no-argument utility:

```bash
postProcess > offline.log 2>&1
```

The tool only visits available time directories, so offline output cannot recover an online probe's time that was never saved. Preserve online output before generating the offline series; they may share the same result directory. Compare only coincident, authorized times during the interpolation check. If the installed distribution's help or dictionary interpretation differs, stop and review the exact build. Do not use full-field reconstruction as an unplanned production I/O operation just to verify a probe.

## Apply a known-answer fixture before comparing real series

Extract the scalar or one selected component at the intended coordinate to a normalized two-column table of physical time and field value. The translation must validate probe header locations, component numbers, dimensions, out-of-bounds evidence and uniqueness of rows first. Matching by row index silently accepts missing times. In the small original synthetic fixture below, exact rational timestamps are used deliberately; for actual parsing use the textual numeric representation and a carefully documented time tolerance if needed, ensure one-to-one matches, and reject ambiguous matches.

```python
from fractions import Fraction as F
def compare(ref, candidate):
    r, c = dict(ref), dict(candidate)
    if len(r) != len(ref) or len(c) != len(candidate):
        raise ValueError("duplicate timestamp")
    if r.keys() != c.keys():
        raise ValueError("timestamp mismatch")
    return max(abs(r[t] - c[t]) for t in r)

reference = [(F("0.1"), F("2")), (F("0.2"), F("4"))]
assert compare(reference, list(reversed(reference))) == 0
try:
    compare(reference, [(F("0.1"), F("2")), (F("0.3"), F("4"))])
except ValueError as e:
    assert str(e) == "timestamp mismatch"
else:
    raise AssertionError("missing-time case accepted")
print("synthetic timestamp join: pass")
```

On actual data reject NaN, unknown dimensions, missing coordinate headers, anomalous discontinuities and duplicates, then compare error norms and domain-specific tolerances. Point-wise peak deviation, phase error and signal frequency content can be more important than mean agreement. If time-step control or convergence changes the physical output, first resolve that solver issue independently instead of relaxing probe tolerances.

## Choose the output strategy by valid results

Record both full application wall time and post-processing time, output bytes and metadata counts from the actual experiment. Include storage latency tails and job resource cost when appropriate. Do not assume four probes reduce solver-side field calculations or all communication, and do not drop full-field checkpoints required for restart or audited subsequent analysis. Sample-rate reduction is justified only after the intended observable remains measurable and the storage reduction improves the completed workflow.

When a lower-output profile fails, restore the validated output dictionary in the scratch case and rerun from the original initial state or a scientifically accepted checkpoint. If a candidate probe strategy lost information at unsaved times, that segment is not recoverable merely because a few sparse snapshots exist. Archive the dictionary, coordinates, timestamp roster and interpolation evidence. Related Wirewalk material: [OpenFOAM decomposition and I/O](/writing/openfoam-domain-decomposition-io-acceptance/), [pressure-solver convergence](/writing/openfoam-pressure-solver-convergence-cost/) and [HPC Applications](/applications/).

Related engineering method: [OpenFOAM fieldAverage: qualify time weighting and restart continuity](/writing/openfoam-field-average-restart-statistics-qualification/).
