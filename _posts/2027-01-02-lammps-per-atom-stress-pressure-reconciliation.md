---
layout: post
title: "LAMMPS per-atom stress: reconcile global pressure and rank ownership"
seo_title: "LAMMPS per-atom stress: reconcile global pressure and rank ownership"
description: "Qualify LAMMPS per-atom stress tensor sums, pressure signs, atom ownership, physical contributions and volume across MPI layouts."
summary: "A measured local NumPy fixture validates stress-volume reconciliation, six-component ordering and duplicate or missing atom rejection."
date: "2027-01-02T04:35:38-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/lammps-per-atom-stress-pressure-reconciliation/
tags: [LAMMPS, Molecular Dynamics, MPI, Stress Tensor, Benchmarking]
content_type: How-to
domain: HPC application performance
application: LAMMPS
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking]
---

Computing per-atom stress can be useful for linking a bulk molecular-dynamics calculation to the local response of a material. It is also a common place to confuse a convenient diagnostic with a physical field. A tensor exported per atom is not automatically a pressure tensor in pressure units. A distributed reduction that loses an atom, repeats a ghost atom, uses a mismatched virial convention or divides by an incompatible volume can produce attractive plots and an incorrect macroscopic answer. Qualify conservation and conventions before changing the MPI decomposition or instrumenting a production run.

The stable LAMMPS documentation examined for this method is the 30 September 2026 release, update 2. The primary references are [compute stress/atom](https://docs.lammps.org/stable/compute_stress_atom.html) and [compute pressure](https://docs.lammps.org/stable/compute_pressure.html). The commands below are a proposed native check on an isolated, approved small model using that interface. LAMMPS itself was not executed here. The executed NumPy fixture uses artificial stress-volume contributions, not output from a molecular simulation.

## Reconcile compatible physical quantities

LAMMPS documents the per-atom stress tensor as the negative of the kinetic contribution and virial contribution. Its conventional stress/atom compute yields a symmetric tensor in the order xx, yy, zz, xy, xz, yz. These quantities have dimensions of pressure multiplied by volume. They are not themselves pressure and should not be divided by one guessed atomic volume merely to produce convenient units for visualization. Determine the scientific meaning and normalization of local stresses separately.

For a qualified three-dimensional system where the included contributions are the same in both the bulk and per-atom computes, reduce each signed stress-volume component exactly once over all owned atoms. If the cell's volume at the same timestep is V, the reconciled pressure component equals minus the corresponding summed stress-volume divided by V. The scalar bulk pressure is minus the sum of the three diagonal components divided by 3V. The diagonal average is not the average of all six tensor entries. Mixing xy with xz might preserve the scalar pressure and still corrupt the directional mechanics.

This relationship has important conditions. The same physical contributions, temperature definition, velocity bias treatment, groups, dimensionality and timestep must be used. For example, the compute pressure documentation describes the temperature compute used for a kinetic contribution. If using a bias-subtracted thermal velocity in the per-atom computation, the corresponding global comparison must represent that same choice. The per-atom stress/atom documentation also notes the omission of the global Lennard-Jones tail correction in per-atom stress. Exclude that correction in the designated qualification model or reconcile its separate documented contribution; do not make an arbitrary correction factor fit the test. The relationship as written here is not a two-dimensional normalization formula.

The alternative centroid/stress/atom computes a nine-component quantity rather than the familiar six-component symmetric tensor. Do not reuse a serializer or six-column fixture to accept a different definition. Record compute style and keywords in the run manifest. If evaluating spatial partitioning, specify how boundary and interaction terms are allocated by the chosen model; a correct global sum is necessary, not sufficient evidence for every atom-level stress.

## Execute a small independent tensor fixture

Save as lammps_stress_fixture.py. The synthetic inputs represent a preassembled stress-volume tensor per identified atom, with distinct owned IDs and six signed components. The reducer uses a fixed positive volume and checks the aggregate against independently specified expected components. It rejects missing and duplicate identities and tests rank-order permutation. This is a local arithmetic check, not a claim that LAMMPS generated these vectors.

```python
import numpy as np

# Synthetic stress*volume values, component order xx,yy,zz,xy,xz,yz.
atom = {11: [-12., -8., -4., 2.,0.,0.],
        15: [-4., -16., -8.,-2.,1.,1.],
        22: [-8., -4., -12.,1.,-1.,2.],
        27: [-16., -12., -4.,3.,2.,-1.]}
V = 20.
def pressure(rows, expected):
    ids = [i for i,_ in rows]
    assert len(ids) == len(set(ids)) and set(ids) == expected
    s = np.array([x for _,x in rows], dtype=np.float64)
    assert s.shape == (len(expected),6) and np.isfinite(s).all()
    components = -s.sum(axis=0)/V
    return components, components[:3].mean()
def allowed(rows):
    try:
        pressure(rows,set(atom))
        return True
    except AssertionError:
        return False

rows = list(atom.items())
p, scalar = pressure(rows, set(atom))
np.testing.assert_array_equal(p, np.array([2.,2.,1.4,-.2,-.1,-.1]))
assert scalar == 1.8
changed = [rows[2],rows[0],rows[3],rows[1]]
assert pressure(changed,set(atom))[1] == scalar
assert not allowed(rows[:-1])
assert not allowed(rows+[rows[0]])
print("NumPy",np.__version__)
print("pressure components:", np.round(p,3))
print(f"scalar pressure: {scalar:.3f}; sign-flipped: {-scalar:.3f}")
print("missing and duplicate IDs rejected: PASS")
print("rank-order permutation invariant: PASS")
```

```console
$ python lammps_stress_fixture.py
NumPy 2.3.5
pressure components: [ 2.   2.   1.4 -0.2 -0.1 -0.1]
scalar pressure: 1.800; sign-flipped: -1.800
missing and duplicate IDs rejected: PASS
rank-order permutation invariant: PASS
```

The actual output demonstrates three distinct failure classes. Negating the sign gives the wrong scalar while preserving its absolute magnitude. Losing or repeating an owned atom cannot be fixed by a floating-point tolerance. Reordering exactly the same contributions must not materially change the sum, although rounding error can change low-order digits in a real MPI reduction. The pressure in this fixture is expressed in consistent synthetic units only.

## Establish the native small-case acceptance

Use an independently approved three-dimensional small model with explicit unit style, boundaries and potential parameters. Do not submit the test to an active production cluster. Work in a fresh staging directory and record LAMMPS build, executable identity, input and data file hashes, atom count and cell representation. Confirm that the reference state has finite velocities and forces and no unresolved physical model warnings.

For a conventional unbiased kinetic plus virial comparison on the all group without an unmatched global tail correction, one proposed instrumentation pattern is:

    compute wt all stress/atom NULL
    compute sx all reduce sum c_wt[1] c_wt[2] c_wt[3] c_wt[4] c_wt[5] c_wt[6]
    variable pcheck equal -(c_sx[1]+c_sx[2]+c_sx[3])/(3*vol)
    thermo_style custom step temp vol press v_pcheck

These lines are not a complete LAMMPS input and were not executed. Insert them only into a separate validated reference input with noncolliding compute and variable names. Ensure its thermo pressure and temperature computes have the corresponding contribution and bias definitions. Run the already qualified initialization or a documented isolated run-zero diagnostic that evaluates the relevant quantities, not an arbitrary uninitialized state. Inspect the computed tensor as well as the scalar. To check the full comparison, export the six ordered global tensor components from a matching pressure compute and the six corresponding reduced components; normalize with the same cell volume on each row. Record all quantities at the same timestep.

For an external reduction, write data from owned atoms with unique atom IDs and explicitly record the timestep, volume and tensor component names. A native all-group global reduction can independently test that reconstruction. Do not sum all visible memory slots in a custom rank exporter: boundary ghosts can represent an atom also owned on another rank. Atom IDs may be sparse. Use the exact accepted identity set rather than requiring a contiguous range, and reconcile membership if the physical model legitimately inserts or deletes atoms. Avoid combining outputs from checkpoints or separate trajectories with the same timestep.

For small values use an absolute tolerance in pressure units and supplement with a relative tolerance for well-separated nonzero components. When totals are produced by cancellation of large positive and negative contributions, characterize numerical sensitivity using the magnitude of accumulated terms; do not force a single tolerance derived only from the scalar. Independently inspect the tensor's off-diagonal components and physical sign on the qualified model. Ensure acceptance includes every required component and timestep.

## Measure instrumentation cost only after correctness

Repeat the same diagnostic across intentionally distinct MPI decompositions on a nonproduction allocation or local machine. Keep atom state, potential, contribution selection, output frequency and numerical precision unchanged. The LAMMPS stress/atom documentation notes an additional cost when using the PPPM long-range method: per-atom stress calculation requires extra FFTs on timesteps where it is computed. That observation is a documented mechanism, not a measured cost in this article. Diagnostic cadence can change solver timing significantly, so compare a reference workload with and without the qualified diagnostic while retaining equivalent scientific outputs.

Separate step time, communication, per-atom data assembly, file output and offline reconciliation where practical. Report total elapsed time and memory cost along with the diagnostic's coverage. Never attribute a speedup to an MPI layout whose diagnostic omits terms, timesteps or atoms. If acceptance fails, return to the uninstrumented reference input, preserve the failing evidence, and resolve convention or ownership disagreement before resuming. Related performance qualification methods examine [neighbor list rebuilds](/writing/lammps-neighbor-list-skin-rebuild-qualification/) and [restart continuity of displacement](/writing/lammps-msd-restart-reference-continuity/). Both reinforce the same principle: hold the physical observable constant while changing the execution strategy.
