---
layout: post
title: "OpenFOAM fieldAverage: qualify time weighting and restart continuity"
seo_title: "OpenFOAM v2312 fieldAverage Time Weighting and Restart Validation"
description: "Validate per-cell arithmetic and time-weighted means, prime-squared statistics and restart state before reducing transient CFD output."
summary: "An exact rational-arithmetic control separates iteration means from time means and detects lost averaging history and omitted between-window variance."
date: "2027-01-02T05:38:44-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/openfoam-field-average-restart-statistics-qualification/
tags: [OpenFOAM, CFD, MPI, Field Statistics, Restart, Scientific Computing]
content_type: How-to
domain: HPC application performance
application: OpenFOAM
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, storage, reliability]
---

A transient CFD job may compute field statistics in situ rather than write every instantaneous full-volume solution to a shared filesystem. That reduces the storage burden and downstream post-processing work, but changes what must be preserved at checkpoint and restart. An apparently plausible mean can sample each solver iteration equally, instead of representing an equal duration of physical time. Restarting with only the mean field, without the correct accumulated duration and statistical state, may change the measurement window while still producing familiar file names. Production adoption needs a numerical and storage acceptance gate, not a comparison of output directory sizes alone.

The [OpenCFD OpenFOAM v2312 fieldAverage reference](https://doc.openfoam.com/2312/tools/post-processing/function-objects/field/fieldAverage/) documents mean, prime-squared mean, time and iteration bases and restart controls. It notes that the calculation is performed per cell and that accumulated time and step counts are stored in the function object's properties dictionary in the corresponding time directory. The [v2312 fieldAverageItem implementation](https://api.openfoam.com/2312/fieldAverageItem_8C_source.html) shows the accumulation of iteration and time counters, including the solver's deltaT. This guide scopes the test to a fixed static mesh, a scalar field, every accepted solver time step and no sliding averaging window. Windowed statistics, vector/tensor fluctuations, changing discretization, mesh motion and surface sampling require separate controls. The local model is executed exact arithmetic; no native OpenFOAM job or cluster benchmark was run.

## Define which statistic the workflow needs

Iteration weighting gives each included sample equal weight. If the accepted steps have unequal durations, a short, rapidly varying interval with many small steps receives disproportionate weight relative to its actual time coverage. Time weighting assigns each sample its documented duration. The result approximates a physical time integral using the accepted sample convention. Neither statistic is automatically a valid estimate of a continuous integral: the sample timestamp, duration association, start and end times, numerical discretization and excluded transients all matter.

For samples x_i and positive weights w_i, let W be their total weight. The weighted mean is sum(w_i x_i)/W. The weighted central second moment, corresponding to the scalar prime-squared statistic for this contract, is sum(w_i (x_i - mu)^2)/W. This is not an unbiased finite-sample variance estimator, and it does not establish uncertainty of the estimated turbulent statistic. Correlation times and physical sampling duration matter for uncertainty. Record the field units, region, component, mesh identity and which time step each weight belongs to.

For merging disjoint segments, retain each segment's weight, mean and unnormalized central moment S. When segment A and B have different means, the combined central moment includes their two internal moments plus (mu_B - mu_A)^2 W_A W_B/(W_A + W_B). Averaging already normalized variances, without the between-segment correction, discards variation between the segment means. This is an independent statistical reference equation, not an assertion about the particular internal representation of the OpenFOAM implementation.

The state needed for a native restart therefore includes the relevant averaging fields, per-field counters, compatible case and mesh, and the proper restart policy. A restarted job meant to collect a new independent averaging interval is a different workflow from a continuation of the original interval. Set its contract explicitly. Retain the exact accepted averaging start/end and any intentional time-step exclusions, not just the final simulation time.

## Execute an unequal-duration and restart oracle

Use four synthetic scalar samples with durations 1, 3, 1 and 5 arbitrary time units. Values differ in the two segments to ensure both iteration/time weighting and the variance merge error are detectable. Compute the two weighting conventions, then split the time ledger into two disjoint segments and check that merging their state exactly reproduces the complete statistic.

Save the following as `foam_average_fixture.py`. It uses Python's fraction arithmetic only; it neither reads field files nor invokes OpenFOAM.

```python
from fractions import Fraction as Q
samples = [(Q(1), Q(0)), (Q(3), Q(4)), (Q(1), Q(0)), (Q(5), Q(2))]
# Ledger stores accumulated weight, mean and unnormalized central moment.
def state(rows):
    W = sum(w for w,x in rows)
    mu = sum(w*x for w,x in rows)/W
    M2 = sum(w*(x-mu)**2 for w,x in rows)
    return W, mu, M2
def merge(a,b):
    wa,ma,Sa=a; wb,mb,Sb=b
    delta=mb-ma; W=wa+wb
    return W, ma+delta*wb/W, Sa+Sb+delta*delta*wa*wb/W
W,mu,S=state(samples)
iteration=state([(Q(1),x) for w,x in samples])
a,b=state(samples[:2]), state(samples[2:])
merged=merge(a,b)
assert merged == (W,mu,S)
lost_between=(a[2]+b[2])/W
assert lost_between != S/W
assert state([(Q(1),x) for w,x in samples])[1] != mu
assert b[1] != mu
print(f"time: duration={W}, mean={mu}, prime2={S/W}")
print(f"iteration: count={iteration[0]}, mean={iteration[1]}, "
      f"prime2={iteration[2]/iteration[0]}")
print(f"restart: merged mean={merged[1]}, prime2={merged[2]/merged[0]}")
print(f"lost history mean={b[1]}, lost cross-window term={lost_between}")
print("Weighted, restart, and lost-history controls: PASS")
```

```console
$ python foam_average_fixture.py
time: duration=10, mean=11/5, prime2=49/25
iteration: count=4, mean=3/2, prime2=11/4
restart: merged mean=11/5, prime2=49/25
lost history mean=5/3, lost cross-window term=23/15
Weighted, restart, and lost-history controls: PASS
```

The time-based mean is 11/5, whereas the iteration-based mean is 3/2. Splitting and combining both segments with the weighted central-moment formula reproduces the original time-based mean and variance. The two negative controls represent history loss and a missing contribution from variation between segment means. These are modeled outcomes for the four constructed values, not native solver or turbulence measurements. The duration assignment is supplied explicitly to the fixture. On a native adaptive run, verify the actual association from accepted steps rather than assume that each file written at the end of a time interval is a full representation of that interval.

## Stage the function-object comparison and restart

Start from a small, existing, validated transient CFD case with fixed topology and a known scalar field p (or another scalar variable suitable for the chosen solver). Do not assume p represents the same dimensional pressure across all solvers. Freeze the field meaning and units from its header and preserve mesh and boundary inputs. Copy the case into separate staging directories; no live production files or checkpoints should be overwritten. Keep the solver identity, OpenFOAM distribution and version, compiler, MPI configuration, temporal/spatial schemes, physical model, tolerances, write schedule and time controls.

The v2312 fieldAverage documentation describes configuration under the functions sub-dictionary of system/controlDict. For this no-window control, use one field and one execution per accepted step. The following is a proposed fragment to integrate into the existing functions dictionary after confirming the actual selected field and lifecycle:

```text
fieldStats
{
    type fieldAverage;
    libs (fieldFunctionObjects);
    fields
    (
        p
        {
            mean yes;
            prime2Mean yes;
            base time;
        }
    );
    restartOnRestart false;
    restartOnOutput false;
    periodicRestart false;
    executeControl timeStep;
    executeInterval 1;
    writeControl timeStep;
    writeInterval 1;
}
```

Use the same function-object name, field configuration and compatible case history for the continuation run. Configure iteration weighting in a separate copy by selecting `base iteration`; do not switch the basis in an existing continued accumulator. A write interval of every step makes the small validation artifacts easy to inspect; it is not the recommended output frequency for a large production case. A production write schedule can change output frequency without changing the requested sampling execution frequency, but verify the actual lifecycle. The v2312 documentation states that use through the postProcess utility is not available for this function object, so do not replace the run-time control with an unsupported offline invocation.

First run short deterministic controls: constant field (mean constant, zero prime-squared), variable field with equal duration steps (iteration and time weighting should agree), then unequal accepted steps with different values. Capture a read-only scalar value roster at a fixed cell or matched global position with sample time and accepted duration, and retain both the fieldAverage outputs and the independent weighted estimate. Count unique samples; ambiguous time association, duplicate execution, missing field values or repeated boundary samples cause failure rather than a silent reweight. For a domain-decomposed case, reconcile the specific cell across rank ownership and reconstruction; local cell numbers are not global physical identities.

Then cut a paired continuation at a written checkpoint. Preserve the accepted time directory, averaging fields such as pMean and pPrime2Mean, and the named function-object Properties dictionary under its uniform subdirectory, including the native parallel case layout. Copy all needed averaging history and solver state using the existing readback and restart procedure, retain hashes, and verify that counts and durations continue from the expected new interval. Compare with an uninterrupted run that uses an equivalent accepted step sequence and prescribed averaging window. Explicitly test an intended reset in an isolated copy using the documented restart control; for a history-continuation contract the reset should fail the comparison with the uninterrupted result. Any discrepancy warrants checking the actual output checkpoint and averaging semantics before attributing it to hardware or filesystem behavior.

## Accept only a scientifically equivalent storage optimization

Define required tolerances for the mean and scalar central second moment, physical averaging duration and complete sample count. Compare maximum field errors and relevant integrated observables rather than a single representative cell. Use absolute tolerance where the true fluctuation approaches zero. Matching total weight alone is insufficient because the wrong time/value association can yield exactly the same weight. For adaptive CFD, numerical trajectory changes between independent decomposition runs can change the samples themselves; separate within-trajectory statistics correctness from acceptance of the two different solver trajectories. The [OpenFOAM point-probes sampling guide](/writing/openfoam-probes-interpolation-time-contract/) discusses the related temporal sampling and coordinate issue.

Only after acceptance should the team benchmark a representative production-like write schedule. Measure accepted wall time, allocated rank-seconds, bytes and files actually written, metadata activity, checkpoint restore time and memory use as available. Include function-object work in time-to-scientifically-eligible statistics. Longer averaging intervals can stabilize estimates while increasing the evidence needed to establish continuity, and retaining output averaged fields has its own memory and storage cost. Do not assume fewer instantaneous dumps automatically imply a smaller peak footprint or faster run.

For deployment, keep a reversible option set and retain independently usable restart checkpoints. If statistics become invalid, stop the isolated trial, restore the last qualified controlDict and restart case, or rerun the averaging interval from its verified beginning. Never splice incompatible state or overwrite the prior eligible statistics. Combine this gate with [OpenFOAM domain decomposition and I/O acceptance](/writing/openfoam-domain-decomposition-io-acceptance/). The local four-sample fixture proves the arithmetic and demonstrates specific failure controls; it does not establish native fieldAverage implementation behavior, physical turbulence convergence or hardware performance.
