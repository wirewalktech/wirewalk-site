---
layout: post
title: "LAMMPS MSD: qualify displacement references across restart partitions"
seo_title: "LAMMPS compute msd: Restart and Unwrapped Displacement Validation"
description: "Verify fixed reference identity, unwrapped coordinates, center-of-mass correction and restart continuity before comparing diffusive molecular simulation performance."
summary: "Separate trajectory continuity from mean-squared displacement reference continuity, using a known-answer displacement ledger with deliberate wrap and restart errors."
date: "2027-01-01T20:36:14-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/lammps-msd-restart-reference-continuity/
tags: [LAMMPS, Molecular Dynamics, Mean Squared Displacement, Checkpoints, Scientific Computing]
content_type: How-to
domain: HPC application performance
application: LAMMPS
app_family: open-scientific-applications
reference_topics: [applications, benchmarking, reliability, storage]
---

Long molecular simulations routinely cross allocation boundaries. Restarting the force calculation correctly is necessary but does not prove that every diagnostic has restarted correctly. Mean-squared displacement (MSD) is especially sensitive to the original coordinate reference: reinitializing that reference when a new job begins converts a diffusion history into a collection of short displacement segments. Wrapped coordinates can cause equally misleading jumps when atoms cross the periodic boundary.

The [LAMMPS compute msd documentation](https://docs.lammps.org/compute_msd.html) and [read_restart documentation](https://docs.lammps.org/read_restart.html) from the release documentation identified as 30 December 2026 describe the relevant semantics. The local fixture below models simple unwrapped one-dimensional coordinates with NumPy; it does not execute LAMMPS, integrate a molecular system or estimate a diffusion coefficient.

## Choose the displacement and reference definitions

For a fixed population of atoms, the MSD measured at time t relative to t0 is the sum of squared displacement lengths divided by the number of atoms. LAMMPS's compute supplies a four-element global vector: three mean squared Cartesian components followed by their sum. That last value is not the square of the mean displacement. The appropriate inference from an MSD curve depends on dimensionality, time range, dynamical assumptions and the science protocol; a ballistic segment is not itself a diffusion coefficient.

Ordinary `compute msd` uses the atom position at definition as the reference, including image flags for unwrapped positions. Wrapping every position into the same primary cell does not preserve displacement after periodic crossings. A reference for a changing group is also invalid for this compute's documented restrictions; do not include deposition or evaporation that changes its atom count. Persist reference time, timestep count, group membership, atom identity, masses, image/box representation and the unit system.

Option `com yes` corrects displacement for center-of-mass drift of the group. This is a different observable from the laboratory-frame displacement, particularly when the group undergoes coherent motion. Center of mass is mass-weighted, while the resulting MSD averages individual squared displacements by number of atoms. Choose the correct convention instead of treating the option as a performance switch.

Option `average yes` measures relative to a running average position over compute calls rather than a fixed initial position. The documentation notes that changing the thermo sampling rate or dividing simulation execution can change those values. It is intended for stationary average positions, for example a crystalline solid near equilibrium, not general diffusing atoms. With restart, the stored averaged positions may be restored but the number of samples used to obtain them is not; the prior aggregate is treated as one sample. Do not apply this option in a fixed-origin continuity gate.

## Model the fixed origin and deliberate failure cases

The deterministic fixture has two atoms in a one-dimensional periodic interval of length 10. One starts just below its upper boundary. The velocities are represented by imposed displacement sequences, not a simulated interaction. The masses differ, so a mass-weighted COM displacement is distinct from the simple arithmetic mean. The model reconstructs the unwrapped positions from the wrapped positions and image indices, compares fixed and drift-corrected displacement histories, and creates a negative control that erroneously restarts the reference at step 2.

Run `lammps_msd_model.py` in a private scratch directory with NumPy. All data are synthetic and memory-resident.

```python
import numpy as np

box=10.; mass=np.array([1.,3.])
start=np.array([9.8,2.0])
d=np.arange(4)[:,None]*np.array([1.,3.])
unwrapped=start+d
wrapped=unwrapped%box
image=np.floor(unwrapped/box).astype(int)
reconstructed=wrapped+box*image
def msd(x, ref, com=False):
    v=x-ref
    if com:
        v=v-np.average(v,axis=1,weights=mass)[:,None]
    return (v*v).mean(axis=1)
fixed=msd(reconstructed,reconstructed[0])
corrected=msd(reconstructed,reconstructed[0],True)
wrapped_wrong=msd(wrapped,wrapped[0])
restart_ok=msd(reconstructed[2:],reconstructed[0])
restart_wrong=msd(reconstructed[2:],reconstructed[2])
print(f"NumPy {np.__version__}; equal atom weighting, masses={mass.tolist()}")
for name,a in [('fixed',fixed),('com_corrected',corrected),
               ('wrapped_wrong',wrapped_wrong),('restart_same_ref',restart_ok),
               ('restart_reset_ref',restart_wrong)]:
    print(f"{name}={np.round(a,6).tolist()}")
assert np.allclose(reconstructed,unwrapped)
assert np.allclose(fixed,[0,5,20,45])
assert np.allclose(corrected,[0,1.25,5,11.25])
assert np.allclose(restart_ok,fixed[2:])
assert not np.allclose(restart_wrong,fixed[2:])
assert not np.allclose(wrapped_wrong,fixed)
```

Actual local execution January 1, 2027 (ET):

```console
$ python lammps_msd_model.py
NumPy 2.3.5; equal atom weighting, masses=[1.0, 3.0]
fixed=[0.0, 5.0, 20.0, 45.0]
com_corrected=[0.0, 1.25, 5.0, 11.25]
wrapped_wrong=[0.0, 45.0, 50.0, 25.0]
restart_same_ref=[20.0, 45.0]
restart_reset_ref=[0.0, 5.0]
```

The fixed-reference curve is continuous and the artificial reset clearly changes it. The wrapped-only curve is wrong for the intended displacement. These are exact known-answer arithmetic effects, not measured transport or performance results. In a real variable or triclinic box, unwrapping and the chosen treatment of box deformation require a separate validated geometry convention; the simple image-times-length model is not sufficient.

## Test actual restart semantics without changing production

Use a previously accepted small periodic simulation from the application's test suite, with a stable atom membership and image information. Preserve the original input, force-field files, executable version and a copy of starting data. Run a continuous reference and a segmented case from identical starting inputs in independent scratch directories. Use the same fixed-origin analysis definition and record the number and identity of atoms in the chosen group.

The LAMMPS documentation explains that computes themselves are not saved in restart files. The displacement compute creates an internal per-atom fix that stores the reference. The restarted input must recreate the same compute and group IDs before its first system-initializing action so the stored fix can be matched and re-enabled. Commands that initialize or migrate the system may discard unmatched state; avoid insertions that alter this sequence.

The following is an unexecuted input fragment for an already initialized small staging model, using the application's validated units, group and dynamics. It records sampled time steps without averaging over earlier samples. Use unique filenames for each branch and for each restarted segment, and do not overwrite the accepted checkpoint.

```text
compute displacement all msd com no average no
fix msdlog all ave/time 100 1 100 c_displacement[1] c_displacement[2] c_displacement[3] c_displacement[4] file msd-segment1.dat
```

The sampling syntax is described in the version's [fix ave/time documentation](https://docs.lammps.org/fix_ave_time.html). Choose a cadence and split point appropriate to the accepted run, then use the normal validated `write_restart` process. In the new process use the accepted `read_restart` and reinstall the rest of the system's required supported fixes and settings; recreate `compute displacement all msd com no average no` with the same IDs before run or other initializing operations. Write the second diagnostic to a distinct file. Do not substitute these two diagnostic lines for a complete set of physics/dynamics input.

Retain log messages indicating stored state was re-enabled. To test the rejection path safely, use the private copy of a tiny restart and create the diagnostic under a different compute ID. The new reference is intentionally wrong for the continuous observable, and the candidate result must not enter the accepted merge. Testing the exact negative behavior depends on the actual executable and saved restart state; do not assert that a particular warning string always appears.

For each run compare the sampled timestep lattice, no missing or extra samples relative to the declared interval, group IDs and atom identities, system-level energy/thermodynamic consistency, and x/y/z and total MSD. Check the sum of component MSD values within precision. Verify the restart segment against the continuous reference at matching physical times, accounting for any documented deterministic or numerical reproducibility limits. If paths diverge due to the dynamics themselves, isolate diagnostic continuity using a prescribed or independently recorded displacement test; a loose tolerance on a stochastic trajectory is not proof of preserved reference state.

## Benchmark useful molecular work across allocation boundaries

Choose accepted tolerances before comparing rank count, accelerator build or checkpoint interval; physical uncertainty and trajectory divergence differ from a discontinuity caused by reinitializing a diagnostic. Measure simulation throughput, elapsed checkpoint and restart costs, diagnostic output frequency and storage footprint separately. Per-atom reference state can increase memory or communication needs; measure actual memory rather than assuming it is negligible. Record the compiler, precision, rank/GPU geometry and exact force style/build. Count accepted integrated time at the specified conditions, not simply printed timesteps.

A candidate is eligible only when the required diagnostic convention is maintained throughout the accepted history. If a checkpoint lacks the necessary diagnostic state, keep the raw data immutable and use an independently validated analysis reconstruction from an appropriate original reference; do not splice incompatible short MSD segments. Roll back to the last known-good input/restart workflow and preserve the failed candidate's evidence for debugging.

## Related engineering guides

- [LAMMPS neighbor-list acceptance](/writing/lammps-neighbor-list-skin-rebuild-qualification/) covers correctness of the dynamics that precede displacement analysis.
- [GROMACS checkpoint and append qualification](/writing/gromacs-checkpoint-append-restart-qualification/) addresses continuation boundaries and complete trajectories.
- [Amber CPPTRAJ RMSD shard reference](/writing/amber-cpptraj-rmsd-shard-reference-validation/) shows why a fixed reference across independent analysis jobs matters.
- [HPC Applications](/applications/) and [Reference Library](/library/) connect molecular and infrastructure workflows.
