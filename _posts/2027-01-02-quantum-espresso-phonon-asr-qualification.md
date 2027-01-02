---
layout: post
title: "Quantum ESPRESSO phonons: qualify the acoustic sum-rule correction"
seo_title: "Quantum ESPRESSO matdyn.x Acoustic Sum Rule and Phonon Validation"
description: "Validate force-constant translation modes, mass-weighted eigenvectors, correction size and optical-mode stability using a two-atom known-answer control."
summary: "A NumPy force-constant model demonstrates that eliminating acoustic translation residuals can still perturb optical eigenvalues or leave a real unstable mode."
date: "2027-01-02T05:38:44-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/quantum-espresso-phonon-asr-qualification/
tags: [Quantum ESPRESSO, Phonons, DFPT, Acoustic Sum Rule, Scientific Computing, Benchmarking]
content_type: How-to
domain: HPC application performance
application: Quantum ESPRESSO
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

Phonon calculations support decisions about vibrational stability, thermal transport, temperature-dependent properties and material selection. A small nonzero acoustic frequency at the zone center can result from incomplete numerical convergence or a force-constant set that does not obey translational invariance. Correcting the acoustic sum rule (ASR) may be legitimate, but the appearance of zero-frequency acoustic modes after correction is not proof that the underlying electronic and vibrational calculation has converged. If the correction substantially changes a relevant optical mode, it can hide a numerical problem that should be resolved upstream.

The [Quantum ESPRESSO 7.5 q2r.x input description](https://www.quantum-espresso.org/Doc/INPUT_Q2R.html) describes converting a set of dynamical matrices into real-space interatomic force constants (IFC). The [7.5 matdyn.x input reference](https://www.quantum-espresso.org/Doc/INPUT_MATDYN.html) documents ASR options, including no correction, diagonal-element translation corrections and optimized projection of force constants. This guide starts with a three-dimensional periodic, nonpolar fixed cell, harmonic IFCs and no nonanalytic long-range term. Polar systems, reduced dimensionality, stress/rotation conditions and magnetic or other coupled modes need their own acceptance plan. The local control executes a small NumPy matrix calculation rather than the native DFPT, q2r or matdyn tools.

## Separate translational invariance from the mass-weighted eigenproblem

Write the real-space IFCs in a fixed atom and Cartesian coordinate order. For a zone-center displacement every unit cell is subject to the same perturbation. Consider the resulting Gamma-point force-constant matrix K, obtained by summing the appropriately indexed real-space blocks. A uniform shift along x, y or z must exert no restoring force in a translationally invariant model. Construct a 3N by 3 matrix T, whose columns are uniform physical displacements in each Cartesian direction. With coherent units and normalization, translational invariance requires K T = 0. Compute residuals before a correction and retain them as quantitative diagnostics of the upstream result.

The eigenproblem uses a different coordinate representation. Let M be the positive diagonal mass matrix, with one atomic mass repeated for each Cartesian degree of freedom. The mass-weighted symmetric matrix D is M^(-1/2) K M^(-1/2). Its eigenvalues represent squared angular frequencies after consistent physical unit conversion. The translated modes of D are proportional to the columns of Z=M^(1/2) T, not T itself. Testing the unweighted uniform vector against a mass-weighted dynamical matrix is generally wrong for a multi-element crystal with disparate masses.

This also matters when comparing output modes. The matdyn documentation distinguishes the Euclidean-orthogonal dynamical-matrix eigenvectors written through `fleig` from normalized phonon displacements written through `flvec`, which are obtained using mass factors and are not generally orthogonal. Freeze the representation before comparing overlaps, orthogonality or translation residuals. A normal-mode direction is also arbitrary up to a sign or phase, and eigenvectors of a repeated or closely spaced eigenvalue may rotate within the relevant eigenspace. Compare subspaces with a defined metric where appropriate, not the signs of individual printed columns.

## Run two translation and stability controls

Consider two atoms, masses 1 and 4 in model units, coupled by three independent identical relative-coordinate springs. The ideal Gamma matrix consists of diagonal spring blocks and negative off-diagonal blocks. It is symmetric and annihilates uniform translations. Deliberately perturb the diagonal blocks to introduce a translation error, then project away the physical translation subspace with an orthogonal projector in the force-constant basis. This projection is an independent illustrative operator; it does not reproduce the exact implementation of matdyn's ASR algorithm on a real-space IFC file.

Save as `qe_asr_fixture.py`. The actual NumPy execution measures only the small synthetic linear algebra.

```python
import numpy as np
k = 8.
I = np.eye(3)
K = np.block([[k*I, -k*I], [-k*I, k*I]])
m = np.repeat([1.,4.],3)
T = np.vstack([I,I]) / np.sqrt(2)
P = np.eye(6) - T @ T.T
M = np.diag(1/np.sqrt(m))
Z = np.sqrt(m)[:,None]*T
bad = K + np.diag([0.12,0.12,0.12,0.06,0.06,0.06])
corrected = P @ bad @ P
def max_component(a): return float(np.max(np.abs(a)))
def spectrum(a):
    return np.linalg.eigvalsh(M @ a @ M)
assert max_component(K @ T) < 1e-12
assert max_component(bad @ T) > .01
assert max_component(corrected @ T) < 1e-12
assert max_component(M @ corrected @ M @ Z) < 1e-12
assert np.allclose(spectrum(K), [0.,0.,0.,10.,10.,10.], atol=1e-12)
assert np.allclose(spectrum(corrected)[:3], 0., atol=1e-12)
assert not np.allclose(spectrum(corrected)[3:], spectrum(K)[3:])
unstable = P @ (-K + 0.01*np.eye(6)) @ P
assert np.min(spectrum(unstable)) < -9
print("NumPy", np.__version__)
print("Raw translation residual:",f"{max_component(bad @ T):.6f}")
print("Projected residual:",f"{max_component(corrected @ T):.3e}")
print("Ideal optical eigenvalues:",np.round(spectrum(K)[3:],6).tolist())
print("Projected optical eigenvalues:",np.round(spectrum(corrected)[3:],6).tolist())
print("Unstable projected minimum eigenvalue:",f"{np.min(spectrum(unstable)):.6f}")
print("Translation, mass basis, optical-change and instability gates: PASS")
```

```console
$ python qe_asr_fixture.py
NumPy 2.3.5
Raw translation residual: 0.084853
Projected residual: 1.253e-15
Ideal optical eigenvalues: [10.0, 10.0, 10.0]
Projected optical eigenvalues: [10.05625, 10.05625, 10.05625]
Unstable projected minimum eigenvalue: -9.993750
Translation, mass basis, optical-change and instability gates: PASS
```

The modeled correction removes the translation residual to numerical precision. However, corrected optical eigenvalues are different from the ideal model; a perfect translational residual does not make them right. The independent instability control starts with a negative restoring-force direction, preserves its translation subspace under projection, and still produces a negative eigenvalue. That case demonstrates a separate material stability gate. No physical frequencies in inverse centimeters, material properties or DFPT results were computed; the eigenvalues use arbitrary consistent model units.

In a real calculation a numerically significant negative eigenvalue can indicate physical instability or unresolved calculation error. Do not delete an imaginary mode simply because a plotted dispersion is expected to be stable. Inspect the displacement pattern, convergence versus basis cutoff, k and q meshes, electronic tolerances, ionic cell and any nonanalytic corrections; compare against a qualified physical model. Small frequency differences near zero require an explicit resolution and uncertainty policy, not a blanket absolute-value transformation.

## Qualify unchanged upstream force constants before deployment

Start with an existing scientifically approved small nonpolar cell in a separate staging directory. Freeze pseudopotential files, masses, species order, lattice vectors, reciprocal-coordinate convention, electronic cutoff and smearing/occupations as applicable, SCF thresholds, DFPT q-grid and convergence conditions. Record the executable identity and the version of pw.x, ph.x, q2r.x and matdyn.x, plus MPI rank and thread placement. Ensure the input units and output frequency convention are understood rather than converting arbitrary dynamical-matrix entries as if they were already frequencies. Keep every upstream dynamical-matrix artifact and the q2r force-constant output immutable once built.

The first comparison must not simultaneously change Born effective charge correction, long-range IFC treatment or ASR policy at different stages. QE distinguishes `zasr` in q2r from `asr` in matdyn; the q2r reference describes its effective-charge sum-rule option. Hold upstream q2r settings fixed and review their semantics for the chosen material. This case excludes polar effects; the documentation specifically ties the `asr='all'` case for infrared-active solids to reading and writing long-range IFC data, and the guide does not propose that option for a polar model.

The proposed matdyn input for a single Gamma point from an already qualified IFC file is shown below. It is documentation-reviewed, not executed. Use separate filenames and output directories for every candidate, and substitute the path to the actual frozen q2r file.

```text
&INPUT
  flfrc='qualified.ifc'
  asr='no'
  dos=.false.
  q_in_cryst_coord=.true.
  flfrq='gamma-raw.freq'
  fleig='gamma-raw.eig'
/
1
0.0 0.0 0.0
```

Repeat with `asr='simple'` and `asr='crystal'` using distinct `flfrq` and `fleig` outputs. The former is documented as the older diagonal force-constant correction for three translations; the latter uses an optimized projection. For XML or other specific input formats follow the reference's file requirements. A complete dispersion comparison needs the exact same reciprocal path, convention, nonanalytic treatment and same set of masses in all conditions. Do not extrapolate the nonpolar Gamma input to polar directional Gamma limits. Keep original and corrected files, record modes and branch assignment, and run a local analysis of the actual available force-constant representation where valid.

## Gate scientific equivalence before MPI and fabric cost

Predeclare thresholds for the raw translation residual and acceptable correction size relative to an IFC norm appropriate to the material, absolute near-zero acoustic frequencies, optical frequency movement and any target eigen-subspace comparison. These are project-specific scientific tolerances, not universal thresholds. If a correction does not preserve required optical or unstable-mode information within the permitted limits, return to the upstream calculation and test mesh, cutoff and electronic/phonon convergence. Inspect modes at additional q points; agreement only at Gamma does not qualify dispersion or a phonon DOS. Compare finite-q branch crossings by physically appropriate mode assignment rather than sorted frequency position alone.

For performance selection, separate the expensive electronic/phonon workload from q2r and matdyn costs. Record full matched end-to-end time, allocated rank-seconds, peak memory, actual MPI topology and I/O volume only when the scientific results are eligible. A comparison that trades a coarse q mesh for a larger ASR correction cannot be treated as pure infrastructure scaling. Keep restart or intermediate files isolated and do not substitute a corrected artifact for the raw source. To roll back, restore the previously qualified q2r input and force-constant file by hash, recover the accepted ASR choice and regenerate outputs into a fresh directory before any physics interpretation.

The adjacent [Quantum ESPRESSO DOS unit and spectral weighting guide](/writing/quantum-espresso-dos-integration-unit-qualification/) explains a complementary integration problem; [Quantum ESPRESSO MPI pools, FFT and diagonalization](/writing/quantum-espresso-mpi-pools-fft-diagonalization/) covers placement choices for electronic workflows. The synthetic oracle demonstrates the mathematical checks only. Native accuracy, runtime, force corrections and any material stability conclusion remain unverified until the actual target experiment is executed.
