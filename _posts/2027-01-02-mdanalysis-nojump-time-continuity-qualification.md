---
layout: post
title: "MDAnalysis NoJump: qualify time-continuous unwrapping before trajectory sharding"
seo_title: "MDAnalysis 2.10 NoJump Unwrapping and Trajectory Shard Continuity"
description: "Verify sequential periodic trajectory unwrapping, box metadata and shard boundary state before molecular diffusion and parallel trajectory analysis."
summary: "A boundary-crossing control shows why stateful unwrapping must precede independently parallelizable trajectory analysis."
date: "2027-01-02T07:33:42-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/mdanalysis-nojump-time-continuity-qualification/
tags: [MDAnalysis, Molecular Dynamics, Trajectory, Periodic Boundaries, Scientific Computing]
content_type: How-to
domain: HPC application performance
application: MDAnalysis
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, storage]
---

Large molecular-dynamics trajectories can make parallel analysis attractive: files are large, frame parsing is expensive, and independent structural calculations can be distributed across a CPU cluster. But a transformation that resolves an atom's periodic image from its previously unwrapped position is intrinsically stateful along the time dimension. Starting a fresh unwrapping transformation at the first frame of each file shard can reset image history at shard boundaries. Every individual shard can appear locally smooth while the combined trajectory has a discontinuity that corrupts the displacement, velocity or diffusion observable.

MDAnalysis 2.10.0 documents this constraint for its `NoJump` transformation. The test here establishes temporal unwrapping before parallel analysis, using a simple known periodic motion and a deliberately broken frame split. It does not validate a force field, a real macromolecule, a diffusion estimator across every ensemble, or the ability to reconstruct an undersampled trajectory. No MDAnalysis package or target HPC trajectory was executed here; the local fixture is a rational model of the documented unwrapping recurrence.

## Specify the periodic trajectory contract

The [NoJump 2.10.0 reference](https://docs.mdanalysis.org/2.10.0/documentation_pages/transformations/nojump.html) explains that the transformation unwraps positions so atoms move no more than half the periodic box dimension between successive frames. Periodic dimensions must be available and usable. The [versioned implementation](https://docs.mdanalysis.org/2.10.0/_modules/MDAnalysis/transformations/nojump.html) makes the state dependency explicit: it sets `parallelizable=False`, stores the previous unwrapped reduced coordinates and tracks frame order. The implementation converts the current Cartesian coordinates using the inverse triclinic box matrix; the new reduced coordinates are the wrapped current reduced position minus the rounded difference from the previously unwrapped reduced position. It then transforms back to Cartesian coordinates using the current frame's matrix.

Frame-zero handling initializes that previous-position state. The implementation checks for unequal frame intervals and resets the reference when encountered under its default continuity checking; it warns if stepping across more than one frame index because the smaller-displacement assumption may not hold. Do not turn those warnings off in an acceptance run merely to obtain throughput. Even with constant frame stride, stored coordinate sampling may be too sparse for reliable reconstruction. The unique image assumption fails if the actual displacement exceeds half the relevant fractional period. A tie at exactly half-period is ambiguous. Recovering the missing image history from wrapped positions alone may be impossible. That is an evidence limit, not a computational cost to be optimized away.

Retain the topology identity and fixed atom ordering; the exact original input trajectory file order; per-frame timestamps, units and physical periodic box matrices; then the validated unwrapping order and algorithm. MDAnalysis trajectory frame indices are positions in a reader's sequence, which need not equal actual simulation step numbers or timestamps. Check restart overlap, gaps and duplicate frames separately. An apparently consecutive reader frame sequence may still bridge a long physical gap; comparing physical times and source simulations is required. A variable-volume triclinic trajectory needs the real box matrix at each frame, not a nominal constant cell, and variable-cell displacement interpretation must be approved by the scientist.

Temporal atom-image continuity is also distinct from making a polymer or multi-domain molecule whole in every frame. If a reference structure begins split across periodic boundaries, decide first how to define chemically meaningful molecular identity, and when to apply a separate whole-molecule reconstruction. Atom-indexed image histories and whole-molecule centering may answer different scientific questions. See the [GROMACS whole-molecule gyration qualification](/writing/gromacs-gyration-whole-molecule-qualification/) and [LAMMPS restart MSD continuity](/writing/lammps-msd-restart-reference-continuity/) for those separate boundaries; no algorithm should be inferred interchangeable across packages.

```text
ordered wrapped frames (atom IDs + time + box)
           │ previous unwrapped reduced coordinate
           v
  sequential NoJump transformation
           │
           v
  immutable, validated coordinate stream
           ├── independent per-frame analysis: shard A
           ├── independent per-frame analysis: shard B
           └── lagged/correlated observable: specific temporal method
```

## Reproduce a boundary failure locally

A fixed one-dimensional unit-cell model has one particle whose fractional wrapped coordinates are 0.8, 0.1, 0.4, 0.7, 0.0 and 0.3. Each real increment is +0.3 periods, less than half a period. A split after the third sample preserves a smooth sequence within each shard, yet the second shard initialization discards the earlier image offset. We deliberately avoid half-integer rounding ties and nonuniform frame times; this is a control of the recurrence, not a general triclinic minimum-image distance algorithm.

Save as `mdanalysis_nojump_fixture.py`. Local execution with Python 3.12.16, January 2, 2027 ET:

```python
from fractions import Fraction as Q

# Wrapped fractional x coordinate of one particle in fixed cell.
wrapped = [Q(8,10),Q(1,10),Q(4,10),Q(7,10),Q(0),Q(3,10)]
def continuous(values, prior=None):
    out=[]
    for x in values:
        u=x if prior is None else x - round(x-prior)
        out.append(u)
        prior=u
    return out
def display(label,seq):
    print(label,",".join(f"{float(x):.1f}" for x in seq))
serial=continuous(wrapped)
naive=continuous(wrapped[:3])+continuous(wrapped[3:])
part1=continuous(wrapped[:3])
stitched=part1+continuous(wrapped[3:],part1[-1])
display("wrapped",wrapped)
display("serial",serial)
display("independent shards",naive)
display("stateful handoff",stitched)
for seq in [serial,naive,stitched]:
    print("net displacement",seq[-1]-seq[0],
          "squared", (seq[-1]-seq[0])**2)
assert naive!=serial and stitched==serial
assert all(abs(b-a)<Q(1,2) for a,b in zip(serial,serial[1:]))
print("time continuity gate PASS")
```

```console
$ python mdanalysis_nojump_fixture.py
wrapped 0.8,0.1,0.4,0.7,0.0,0.3
serial 0.8,1.1,1.4,1.7,2.0,2.3
independent shards 0.8,1.1,1.4,0.7,1.0,1.3
stateful handoff 0.8,1.1,1.4,1.7,2.0,2.3
net displacement 3/2 squared 9/4
net displacement 1/2 squared 1/4
net displacement 3/2 squared 9/4
time continuity gate PASS
```

The complete trajectory moves 1.5 periods, whereas independent shards report a net displacement of 0.5 periods. The end-to-end squared displacement differs by a factor of nine in this intentionally constructed trajectory. Neither number is an experimental diffusion coefficient or a mean-square-displacement result over many origins. The stateful handoff is an abstract arithmetic control using previous unwrapped reduced coordinates, not an instruction to manipulate private attributes of the MDAnalysis class. The native production method should use a supported sequential transformation rather than depend on an internal implementation checkpoint.

## Plan a native regression with an analytical trajectory

Use an isolated environment with MDAnalysis 2.10.0 and compatible NumPy, retain the dependency lock and version prints, and create a fresh test-only Universe. The [MemoryReader documentation](https://docs.mdanalysis.org/2.10.0/documentation_pages/coordinates/memory.html) defines coordinate-array order and the dimensions layout. The [Universe reference](https://docs.mdanalysis.org/2.10.0/documentation_pages/core/universe.html) describes creating a new trajectory reader. Use these interfaces to construct an independent small trajectory in a cubic 10 Å box. A per-frame source atom identity is trivial for one atom in this synthetic case. The expected transformed x-coordinates are 8, 11, 14, 17, 20 and 23 Å. The other two components remain constant.

The following MDAnalysis-native script is proposed but **not executed here**. The independent arithmetic fixture above is the only execution evidence. The native script creates new Universes for each test and copies coordinate arrays so in-memory transformations cannot alter the source data for later comparisons. It does not access clinical or production trajectories and needs no MPI launch. Require the observed version to match the intended environment.

```python
import MDAnalysis as mda
from MDAnalysis.coordinates.memory import MemoryReader
from MDAnalysis.transformations import NoJump
import numpy as np

if mda.__version__ != "2.10.0":
    raise RuntimeError("requalify for changed MDAnalysis version")
wrapped = np.zeros((6,1,3), dtype=np.float32)
wrapped[:,0,0] = [8,1,4,7,0,3]
wrapped[:,0,1:] = 2
def run(coords):
    n = len(coords)
    dims = np.tile([10,10,10,90,90,90], (n,1))
    u = mda.Universe.empty(1)
    u.load_new(coords.copy(), format=MemoryReader,
               order="fac", dimensions=dims)
    u.trajectory.add_transformations(NoJump())
    return np.stack([ts.positions.copy() for ts in u.trajectory])

complete = run(wrapped)
naive = np.concatenate((run(wrapped[:3]), run(wrapped[3:])))
expected = np.array([8,11,14,17,20,23])
print("complete x", complete[:,0,0])
print("independent x", naive[:,0,0])
if not np.allclose(complete[:,0,0], expected,
                   rtol=0, atol=1e-5):
    raise RuntimeError("serial unwrapping failed")
if np.allclose(naive[:,0,0], expected,
               rtol=0, atol=1e-5):
    raise RuntimeError("failure control lacks boundary coverage")
```

Save the script as `nojump_native_probe.py` and run `python nojump_native_probe.py` only in the approved environment. The expectation above is analytical, not output from a run. Retain warnings and actual output; do not infer a pass from the proposed command. The illustrative tolerance of 1e-5 Å is for the short, well-conditioned synthetic coordinate control, not a diffusion acceptance limit. Add shape and finite-value checks, compare stationary coordinates and images, and validate a second case with variable nonorthogonal cell matrices and a reference path stored unwrapped before generating wrapped test frames. Check that source trajectory time spacing, identity and box metadata are preserved across the reader and writer used in the real pipeline. Subsampling correctness should be tested against a finer trusted trajectory rather than inferred from processor utilization.

## Stage parallel downstream analysis safely

The [AnalysisBase API](https://docs.mdanalysis.org/2.10.0/documentation_pages/analysis/base.html) distinguishes analysis that operates independently on each frame and has an appropriate backend and aggregator from stateful processing. This supports a two-stage deployment: qualify unwrapping over the full ordered trajectory first, write a new immutable scratch artifact or retained in-memory stream, then parallelize only operations whose frame independence and aggregation semantics are documented and independently checked. If writing an intermediate trajectory, confirm the writer does not wrap or truncate coordinates, quantize below approved accuracy, drop box/step metadata or change atom order. Read it back across the intended shard boundaries and compare coordinates, boxes and times to the verified serial stream. For production-sized artifacts plan scratch capacity, bandwidth and explicit retention policy; do not overwrite the original wrapped trajectories.

An MSD calculation is a separate temporal estimator. The [MDAnalysis EinsteinMSD documentation](https://docs.mdanalysis.org/2.10.0/documentation_pages/analysis/msd.html) calls for unwrapped coordinates; arbitrary independent means over time shards cannot generally be combined into all time origins and lag pairs. Record selection, per-particle versus molecular COM semantics, drift removal if approved, lag and sampling time, valid origins at each lag, and treatment of stationarity or box change. Preserve both serial reference and cross-boundary origin counts. Distinct independent simulation replicas may be analyzed independently, not silently stitched as one trajectory. Do not calculate a proposed long-time diffusion coefficient until observations, time interval, ensemble and regression window are independently justified.

Benchmark cold read, sequential transform, scratch write and verified readback, parallel analysis, aggregation and accepted results separately. CPU placement and memory footprint can limit trajectory processing while shared storage contention dominates a many-worker phase. Measure wall time and scratch bytes for completed, physically valid analyses, not aggregate frames/s from broken independent unwrapping. A candidate that passes the local coordinate regression but alters the final scientific observable must remain blocked. If a shard boundary, box metadata or reference continuity check fails, discard the derived stream, reset to a fresh Universe and regenerate sequentially from immutable inputs; do not stitch by adjusting only the plotted MSD series after the fact. The procurement decision is whether the additional storage or CPU capacity reduces time to *validated analysis*, including the mandatory serial transformation and its verification.
