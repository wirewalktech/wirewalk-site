---
layout: post
title: "Qualify OpenFOAM signed boundary flux before comparing CFD speed"
seo_title: "OpenFOAM v2312 continuity: signed boundary flux acceptance"
description: "Check outward signed volumetric flux across every physical boundary, match solver time and provenance, and detect global mass-balance failures before scaling."
summary: "A continuity acceptance procedure uses surfaceFieldValue patch sums and a locally executed reference checker, without confusing global conservation with residual convergence."
date: "2027-01-01T16:39:08-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/openfoam-signed-boundary-flux-qualification/
tags: [OpenFOAM, CFD, Continuity, MPI, Benchmarking]
content_type: How-to
domain: HPC application performance
application: OpenFOAM
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking]
---

A CFD scaling result is not acceptable merely because the pressure residual reached a configured stopping tolerance. A simulation may appear to complete faster while obtaining a different flow distribution, stopping at a different iteration or leaking continuity error through a boundary that was omitted from measurement. Before comparing speeds, establish an explicit signed boundary-flux balance at a matched solution state.

This guide targets an OpenCFD OpenFOAM v2312 steady, single-region, static-mesh, incompressible, source-free case with ordinary noncoupled inlet/outlet/wall boundaries. It uses `surfaceFieldValue` while the solver is running and assumes that the volumetric face-flux field `phi` is present. The [version-specific documentation](https://doc.openfoam.com/2312/tools/post-processing/function-objects/field/surfaceFieldValue/) identifies the signed summation operation and output format. Direct retrieval of the documentation pages was unavailable during preparation; the indexed primary project documentation and API excerpts were reviewed. The native solver procedure has not been executed in the local Wirewalk environment. The independent seven-case synthetic admission fixture below was executed locally.

## Establish the physical contract

In the stated, restricted case, summing outward normal volumetric flow across the external boundary should yield approximately zero. Inward flux is negative under the outward-face convention. A stationary impermeable wall should have zero normal flow. Flow through each patch is the signed sum of its face fluxes. A field stored as face-integrated volume flux has dimensions [0 3 -1 0 0 0 0] in OpenFOAM units; verify the actual field's dimensions and solver convention. Do not multiply by face area again or sum absolute face fluxes to obtain the net signed flow.

For an artificial manifold with one inlet and two outlets, a consistent set of signed net patch flows might be -1.00, +0.60, +0.40, and 0 cubic meters per second on the inlet, two outlets and wall patches, respectively. These are illustrative design values, not outputs from any solver. A one-port outlet deficit can be detected by the signed sum; however two wrong branch predictions may cancel, so check independently meaningful branch flow targets as well.

Make a roster of real external patches from the exact mesh boundary description. Include every wall; otherwise the test assumes away an important leak path. Exclude partition interfaces from the roster because they are internal surfaces introduced by decomposition. Coupled, cyclic, multiregion and moving boundaries require their own balance accounting. Compressible, multiphase and transient accumulation problems may require mass rather than volume flux, plus physical storage and source terms. Do not apply this simple steady volumetric statement to them.

## Collect native data in a private staging case

Start from a small, already correct case with v2312 and a documented steady incompressible solver, matching mesh, boundary conditions and discretization. Make an isolated case copy; verify the resolved path and required disk quota first. Use the same approved executable, environment and task allocation as the baseline. Save the original controlDict and do not edit a shared or production case. Verify that `phi` is a surface scalar flux of the expected dimensions. Set a fixed bounded iteration window appropriate for the small case, and use an equal completed-state criterion for each trial.

Within the existing `functions` dictionary of the private `system/controlDict`, define one uniquely named function object per external patch. Example for an actual patch named `inlet`:

```text
flux_inlet
{
    type          surfaceFieldValue;
    libs          (fieldFunctionObjects);
    log           true;
    writeControl  timeStep;
    writeInterval 1;
    writeFields   false;
    regionType    patch;
    name          inlet;
    operation     sum;
    fields        (phi);
}
```

Make equivalent definitions for the *actual* names of every outlet and wall, changing both the function object key and the patch name. Sampling every iteration is appropriate for this small bounded qualification only; excessive writes in production can perturb timing. Set the precision of logged field values high enough to resolve the agreed tolerance and keep it consistent. Inspect the completed solver log to verify the function objects ran and did not silently skip the field. Do not assume a standalone postprocessing utility has the same loaded fields or function-object support as the solver runtime.

For a prevalidated simpleFoam case, use the version-provided executable in a private directory. For example, with the approved v2312 environment already loaded, a staged serial invocation is:

```bash
cd /private/scratch/qualified-case
foamVersion
checkMesh > log.checkMesh 2>&1 &&
  simpleFoam > log.simpleFoam 2>&1
```

The path above is a placeholder, and the controlDict must already specify the bounded test; the commands have not been executed here. For a decomposed copy, use the established decomposition and MPI launch procedure under the scheduler allocation. Capture exact application version, mesh checksum/manifest, patch names, rank count, decomposition, solver settings, function-object settings, output precision and original log files. For timing comparisons, use separately identified equivalent instrumentation windows and verify the accepted scientific state.

The documented per-function-object result file is under `postProcessing/<function object>/<start time>/surfaceFieldValue.dat`. Check its header, field name, selected region, scale factor, and reported solver time before collecting records. For parallel runs consume the globally reduced patch result per object, not a second sum across rank log fragments. Ensure each selected record belongs to one attempt and one completed solver time; restarted output directories may overlap. A directory name indicating start time is not the sample time. Normalize the selected values into one ordered table of patch, sample time, units, attempt ID and signed flow. Treat missing output as an admission failure, not as zero.

## Test the arithmetic and provenance gate

Define inflow as the magnitude of the sum of negative *net patch flows*, outflow as the sum of positive net patch flows, and imbalance as absolute net total divided by the larger of inflow and outflow. Reject a nonfinite or incomplete input before computation. Near stagnant flow needs a separately agreed absolute bound; a relative metric is not meaningful as the denominator approaches zero. Set the relative threshold and flow floor before benchmarking according to the physical problem. The values used by the synthetic reference checker are testing thresholds only, not universal CFD criteria.


```python
from decimal import Decimal as D

expected = {"inlet", "outletA", "outletB", "walls"}
time, units, epoch = "100", "m3/s", "run-A"

def assess(rows, tolerance=D("0.001"), flow_floor=D("0.000001")):
    if len(rows) != len(expected) or {row[0] for row in rows} != expected:
        return "reject roster"
    if any((t, u, e) != (time, units, epoch) for _, t, u, e, _ in rows):
        return "reject provenance"
    q = [D(row[-1]) for row in rows]
    if any(not v.is_finite() for v in q):
        return "reject nonfinite"
    inflow = sum(-v for v in q if v < 0)
    outflow = sum(v for v in q if v > 0)
    denominator = max(inflow, outflow)
    if denominator < flow_floor:
        return "indeterminate low flow"
    balance = abs(sum(q)) / denominator
    if balance > tolerance:
        return "reject imbalance"
    return "pass global gate"

def rows(values):
    return [(patch, time, units, epoch, q)
            for patch, q in zip(("inlet", "outletA", "outletB", "walls"), values)]

balanced = rows(("-1", "0.60", "0.40", "0"))
mixed = balanced.copy()
mixed[2] = ("outletB", "99", units, epoch, "0.40")
cases = [
    ("balanced", balanced, "pass global gate"),
    ("outlet deficit", rows(("-1", "0.60", "0.35", "0")), "reject imbalance"),
    ("missing wall", balanced[:-1], "reject roster"),
    ("duplicate inlet", balanced + [balanced[0]], "reject roster"),
    ("mixed time", mixed, "reject provenance"),
    ("nonfinite", rows(("-1", "NaN", "0.40", "0")), "reject nonfinite"),
    ("near zero", rows(("-1e-9", "1e-9", "0", "0")), "indeterminate low flow"),
]
for label, record, wanted in cases:
    actual = assess(record)
    assert actual == wanted, (label, actual, wanted)
    print(f"{label}: {actual}")
```

Observed from the exact synthetic Python fixture on January 1, 2027:

```text
balanced: pass global gate
outlet deficit: reject imbalance
missing wall: reject roster
duplicate inlet: reject roster
mixed time: reject provenance
nonfinite: reject nonfinite
near zero: indeterminate low flow
```

The fixture tests normalized records, not the native OpenFOAM parser or a physical CFD solution. It deliberately rejects records from a different attempt or time, and detects a deficit without hiding it under unsigned flow arithmetic. It does not distinguish backflow within a patch with a positive net outflow. If backflow is important, characterize separate positive and negative face contributions and additional physical quantities; cancellation within patches is real but can hide undesired flow. Likewise, an overall balanced flux may conceal local divergence. Inspect continuity diagnostics and physically relevant validated local quantities such as pressure loss, recirculation and branch flow distribution.

## Use the gate in scaling acceptance

Compare fixed-mesh runs only after accepting the matched scientific state. Record total elapsed solve time, iteration count, pressure/velocity convergence information, branch flow quantities and instrumentation overhead; a job with fewer iterations may not be solving the same target problem. A repeatable imbalance discrepancy at rank boundaries warrants investigation of decomposition, solver convergence and field/patch selection before attributing the difference to fabric performance.

If a run fails, retain the original logs and matched-time output, stop any speedup claim, and discard the staged result from the accepted comparison. Restore the untouched baseline controlDict or remove the private copy when evidence preservation is complete. No cluster-wide settings need to change for this test. For a more complex physics case, derive an appropriate conservation equation and validate it independently instead of relaxing the gate until every run passes.

## Related reading and primary references

- [OpenFOAM pressure solver convergence and cost](/writing/openfoam-pressure-solver-convergence-cost/) separates pressure solver and application cost.
- [OpenFOAM domain decomposition and I/O acceptance](/writing/openfoam-domain-decomposition-io-acceptance/) covers controlled parallel staging.
- [OpenFOAM probes and interpolation time contract](/writing/openfoam-probes-interpolation-time-contract/) complements boundary flux with point-observation consistency.
- [OpenCFD v2312 surfaceFieldValue documentation](https://doc.openfoam.com/2312/tools/post-processing/function-objects/field/surfaceFieldValue/), [v2312 surfaceFieldValue API](https://api.openfoam.com/2312/classFoam_1_1functionObjects_1_1fieldValues_1_1surfaceFieldValue.html) and [v2312 postProcess usage](https://doc.openfoam.com/2312/tools/post-processing/utilities/postProcess/).

Related engineering method: [OpenFOAM forces: qualify moment origin and parallel patch reduction](/writing/openfoam-forces-moment-origin-reconciliation/).
