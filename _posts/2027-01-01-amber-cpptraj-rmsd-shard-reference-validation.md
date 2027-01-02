---
layout: post
title: "Amber CPPTRAJ: qualify RMSD reference consistency before sharding trajectories"
seo_title: "AmberTools CPPTRAJ RMSD Fixed Reference and Parallel Trajectory Validation"
description: "Validate fixed-reference RMSD, atom ordering, fitting semantics and trajectory-shard boundaries in AmberTools CPPTRAJ before parallel molecular analysis."
summary: "Distinguish coordinate fitting from deformation and verify every trajectory shard uses one fixed reference before distributed analysis."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/amber-cpptraj-rmsd-shard-reference-validation/
tags: [Amber, AmberTools, CPPTRAJ, Molecular Dynamics, RMSD, Scientific Computing]
content_type: How-to
domain: HPC application performance
application: AMBER
app_family: open-scientific-applications
---

A large molecular dynamics ensemble may spend more time reading and analyzing trajectories than integrating them. Parallelizing post-processing by trajectory shard is attractive, but it introduces a subtle correctness question: does every process measure displacement relative to the same molecular configuration? Resetting the RMSD reference at each shard's first frame can change the scientific interpretation while the analysis becomes faster.

This guide targets CPPTRAJ 6.29.13, the version [tagged for AmberTools 25](https://github.com/Amber-MD/cpptraj/releases/tag/v6.29.13). The developer-maintained AMBER-hub documents the [rmsd action](https://amberhub.chpc.utah.edu/rmsd/), [reference input](https://amberhub.chpc.utah.edu/reference/) and [trajectory frame selection](https://amberhub.chpc.utah.edu/trajin/). The hub is rolling documentation; verify the installed build's accepted keywords against its own help before launch. No AmberTools executable was available here. We executed an independent NumPy coordinate fixture, not the CPPTRAJ procedure or a molecular runtime benchmark.

## 1. Decide which RMSD is meaningful

Unweighted RMSD between n corresponding positions is the square root of the average squared Euclidean distance, not the root mean square of each Cartesian component separately. Best-fit RMSD removes rigid-body translation and proper rotation; it can remain near zero while a molecule travels across the simulation box. A no-fit calculation retains those movements. Mass weighting answers a different question, emphasizing heavier selected atoms. Choose the atom masks, correspondence, weighting, periodic imaging and fitting before measuring performance.

CPPTRAJ's documented default RMS fit can modify the coordinates of the action stream; its `nomod` option performs the fit while preserving original coordinates for later actions. Its `first` reference selects the first frame processed. That is unsuitable when two independently started workers should compare different portions of a trajectory to a **single** common frame. Read a fixed reference file instead; independently confirm identical topology, atom ordering and mask membership.

Never compare periodic wrapped coordinates with differently imaged reference coordinates merely because both have the same atom count. For a real periodic trajectory preserve the same scientifically justified imaging and unwrapping policy before fitting. A fitted RMSD cannot repair a molecule artificially split by a periodic boundary.

## 2. Generate a synthetic known-answer test

Four noncoplanar points define a geometric fixture without any solvent, periodic cell or force-field semantics. Frame zero matches the reference; frame one translates all points by (3,-4,0) angstrom; frame two rigidly rotates and translates them; frame three displaces one point by one angstrom. Expected raw RMSD is zero at frame zero, five angstrom at frame one and 0.5 angstrom at frame three. The first three best-fit RMSDs should be essentially zero, while the last is positive.

Run the following Python program in a fresh scratch directory. It writes one reference PDB and four individual coordinate PDB files, preserving atom order and limiting coordinates to precision represented in those files. No dynamics are performed; the alanine C-alpha labels are just an unweighted four-point geometry. Save as `rmsd_fixture.py`.

```python
import numpy as np
from pathlib import Path

ref = np.array([[0., 0., 0.], [1., 0., 0.],
                [0., 2., 0.], [0., 0., 3.]])
rot = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])
changed = ref.copy()
changed[1, 0] += 1.
frames = [ref, ref + [3., -4., 0.],
          ref @ rot + [3., -4., 0.], changed]

def rms(x, y):
    return np.sqrt(np.mean(np.sum((x-y)**2, axis=1)))

def fitted(x, y):
    a, b = x-x.mean(axis=0), y-y.mean(axis=0)
    u, _, vt = np.linalg.svd(a.T @ b)
    d = np.eye(3)
    d[-1, -1] = np.linalg.det(u @ vt)
    return rms(a @ (u @ d @ vt), b)

def pdb(path, xyz):
    if path.exists():
        raise FileExistsError(path)
    lines = [
        f"ATOM  {i:5d}  CA  ALA A{i:4d}    "
        f"{x:8.3f}{y:8.3f}{z:8.3f}{1.0:6.2f}{0.0:6.2f}           C"
        for i, (x,y,z) in enumerate(xyz, start=1)
    ]
    path.write_text("\n".join(lines + ["END"]) + "\n", encoding="ascii")

raw = [rms(f, ref) for f in frames]
fit = [fitted(f, ref) for f in frames]
assert np.allclose(raw[:2], [0., 5.])
assert np.allclose(fit[:3], [0., 0., 0.], atol=1e-12)
assert np.isclose(raw[3], .5)
assert 0 < fit[3] <= raw[3]
pdb(Path("reference.pdb"), ref)
for i, f in enumerate(frames):
    pdb(Path(f"frame{i}.pdb"), f)
print("raw A:", [f"{v:.6f}" for v in raw])
print("fit A:", [f"{v:.6f}" for v in fit])
print("NumPy",np.__version__,"reference checks: PASS")
```

The independent reference uses a singular-value decomposition and a determinant correction to prohibit improper rotations (reflections). Here is the actual application output on January 1, 2027, using NumPy 2.3.5 in a local temporary directory.

```console
$ python rmsd_fixture.py
raw A: ['0.000000', '5.000000', '5.916080', '0.500000']
fit A: ['0.000000', '0.000000', '0.000000', '0.383027']
NumPy 2.3.5 reference checks: PASS
```

These are values computed by the independent geometry oracle. They are neither CPPTRAJ measurements nor values from an actual protein trajectory.

## 3. Compare the complete trajectory with separately processed shards

First confirm the CPPTRAJ version, topology reader and command help in your dedicated environment. The following unexecuted input is intended for the baseline above. Save it as `whole.in` in the same fresh directory; use the four-atom PDB as topology and reference. Inspect the parser's log, number of loaded frames and selected atom count before accepting the result.

```text
parm reference.pdb
reference reference.pdb
trajin frame0.pdb
trajin frame1.pdb
trajin frame2.pdb
trajin frame3.pdb
rmsd RAW @1-4 reference nofit out whole-raw.dat
rmsd FIT @1-4 reference nomod out whole-fit.dat
run
```

Then run using the installed CPPTRAJ executable, capturing its stdout and stderr.

```bash
cpptraj -i whole.in > whole.log 2>&1
```

Expected four numeric rows (after any headers/comments) should correspond to global frame IDs 0 through 3 in input order. Compare raw and fitted values to the independent oracle with a tolerance that accounts for the report's printed decimal precision: for this simple fixture a proposed absolute RMSD tolerance of 0.001 angstrom is conservative, not a domain-wide trajectory threshold. A PDB parse failure, atom count mismatch or unexpected numeric-row count is a test failure, not a reason to quietly skip the fixture.

Create two fresh shard input files with the same topology and fixed reference: shard A reads frame0 and frame1; shard B reads frame2 and frame3. Use separate raw, fitted and log filenames. Because these are single-frame files, their output frame indices may be local ordinal positions; record a manifest mapping each shard and local row to the global input frame. Reassemble rows by that map and compare all values against `whole-raw.dat` and `whole-fit.dat` at the predeclared tolerance. Include a negative-control experiment with the second shard using the `first` reference for a no-fit action. Its first reported displacement will be zero by definition despite the common reference predicting 5.916080 angstrom. That mismatch is the bug this qualification catches.

On a real multi-frame file, use documented `trajin` start/stop/offset controls and establish the inclusive frame-range manifest before independent runs. Preserve each original trajectory name, frame number, reference checksum, mask, fit/no-fit mode, topology checksum, executable version and case-specific imaging settings. Never combine whole and shard outputs by filename sorting alone.

## 4. Scale only the validated analysis

Compare elapsed time and accepted frames per second at fixed input size across worker counts; record actual nodes, CPU binding, memory, filesystem, storage path, trajectory file format, compression and the total bytes read. Time reading and analysis separately when trustworthy per-phase measurements are available. Independent jobs scanning one compressed file may contend on shared storage; pre-staging admissible copies or partitioning the original trajectory can shift rather than remove costs. Count staging and output-merge time in end-to-end comparisons.

Not all CPPTRAJ actions permit independent trajectory shards. History-dependent analyses, workflows comparing a frame to its predecessor, and stateful filters need boundary state or a different decomposition. This guide is limited to per-frame fixed-reference RMSD after a consistent coordinate preprocessing pipeline. A global scientific output review should verify index sets, duplicate/missing frames, numeric errors and the physical rationale for the atom mask. Reject acceleration if reassembled output fails those checks, even if the reported throughput is excellent.

For related molecular qualification methods, read [OpenMM force and precision acceptance](/writing/openmm-platform-precision-force-qualification/), [LAMMPS neighbor-list qualification](/writing/lammps-neighbor-list-skin-rebuild-qualification/) and the [open scientific application collection](/applications/open-scientific-applications/).

Related engineering method: [Amber CPPTRAJ: qualify volume-normalized RDFs before merging trajectory shards](/writing/amber-cpptraj-radial-volume-normalization-qualification/).
