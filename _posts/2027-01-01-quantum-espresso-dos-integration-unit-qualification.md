---
layout: post
title: "Quantum ESPRESSO DOS: qualify energy units and weighted spectral integration"
seo_title: "Quantum ESPRESSO dos.x: Smearing, k-Point Weights and DOS Validation"
description: "Validate Quantum ESPRESSO density-of-states energy grids, occupation conventions, broadening units and weighted spectral windows before comparing HPC workflow configurations."
summary: "A synthetic Gaussian DOS oracle exposes k-point weighting and Rydberg/eV width errors that leave the total integrated state count unchanged."
date: "2027-01-01T21:31:39-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/quantum-espresso-dos-integration-unit-qualification/
tags: [Quantum ESPRESSO, Electronic Structure, Density of States, Scientific Computing, Benchmarking]
content_type: How-to
domain: HPC application performance
application: Quantum ESPRESSO
app_family: open-scientific-applications
reference_topics: [applications, benchmarking, reliability, parallel-programming]
---

Electronic-structure workflows often compare different processor counts, k-point pools, pseudopotential choices or numerical settings by examining a density-of-states (DOS) curve after the electronic calculation. Two curves can look broadly similar and even integrate to the same total state count while misrepresenting the distribution of states near a physically important energy range. A common trap is to confuse the configured broadening width with the energy-grid spacing or to reconstruct an equally weighted histogram from k-points whose weights differ.

The [Quantum ESPRESSO 7.5 dos.x input reference](https://www.quantum-espresso.org/Doc/INPUT_DOS.html) explicitly documents the output energy units, integration method and broadening. The [pw.x input reference](https://www.quantum-espresso.org/Doc/INPUT_PW.html) documents the parent calculation and k-point/occupation inputs. The local example below actually executes an independent NumPy Gaussian model, not Quantum ESPRESSO, a DFT calculation or a performance measurement.

## Declare the spectral question and input state

A DOS is a distribution of available electronic states as a function of energy. Its shape depends on the parent eigenvalues, their k-point weights, spin convention, included bands and the integration/broadening method. The integral over all represented states differs from an electron-count expectation unless the spin, occupation weighting, energy window and physical model make that comparison valid. Do not equate an arbitrary partial DOS integral with the total electrons or treat a finite-width near-edge feature as automatically physical.

For QE 7.5 dos.x the official reference specifies `degauss` in Rydberg, while `Emin`, `Emax` and `DeltaE` are in electron-volts. The resulting total DOS is expressed in states/eV against energy in eV. One parameter describes spectral broadening, another output grid spacing; they are not interchangeable. A user who wants broadening of approximately 0.272 eV would use roughly 0.02 Ry for that width, not 0.272 Ry.

The reference documents choices for Brillouin-zone summation, including smearing and several tetrahedron methods. It also describes fallback behavior when no broadening is provided, including inheritance of prior electronic parameters. Select the intended method explicitly and validate the k-point grid requirements as documented, rather than assuming that changing a single parameter keeps the remaining integration policy identical. This guide focuses on a deliberately simple Gaussian width/weight contract; it makes no claims of equivalence between tetrahedron or other smearing techniques.

Retain the exact parent data version, checkpoint generation, k-point weights and band count, spin or noncollinear settings, pseudopotential identity, energy-reference alignment and electronic convergence. If comparing materials or calculations with different Fermi levels, establish and record an appropriate energy-reference convention. A shift made automatically just to overlay peaks may conceal a meaningful physical difference.

## Prove the weighted spectral integration with synthetic states

The fixture creates two k-points, each with two energy levels, and normalized weights 0.25 and 0.75. Each modeled state contributes a Gaussian with unit area before k weighting. Treat this as a one-spin toy distribution; no spin factor or occupations are inferred from real QE data. Use a broad grid so the full state count is approximately two. Two deliberate failure cases use equal weights or interpret 0.02 Ry as 0.02 eV.

Save as `qe_dos_weights.py` in a private directory with NumPy 2.3.5. The expression is a mathematical Gaussian density, independent of QE's actual implementation details; it tests the conceptual weight and width relationship.

```python
import numpy as np

# A one-spin, two-k-point, two-band synthetic Gaussian DOS.
E=np.linspace(-4.,5.,9001)
levels=np.array([[-1.,1.],[0.,2.]])
weights=np.array([0.25,0.75])
ry_to_ev=13.605693
degauss_ry=0.02
def dos(w,width_ev):
    delta=E[None,None,:]-levels[:,:,None]
    return np.sum(w[:,None,None]*np.exp(-(delta/width_ev)**2)
                  /(np.sqrt(np.pi)*width_ev),axis=(0,1))
width=degauss_ry*ry_to_ev
good=dos(weights,width)
unweighted=dos(np.ones(2)/2,width)
wrong_units=dos(weights,degauss_ry)
area=lambda v: np.trapezoid(v,E)
low=E<=-.5
window=lambda v:np.trapezoid(v[low],E[low])
print(f"NumPy {np.__version__}; modeled width={width:.6f} eV")
print(f"integrated states: weighted={area(good):.9f}, equal-weight={area(unweighted):.9f}, wrong-width={area(wrong_units):.9f}")
print(f"states <= -0.5 eV: weighted={window(good):.6f}, equal-weight={window(unweighted):.6f}")
print(f"peak DOS correct={good.max():.6f}, wrong-width={wrong_units.max():.6f} states/eV")
assert abs(area(good)-2)<1e-8 and abs(area(unweighted)-2)<1e-8 and abs(area(wrong_units)-2)<1e-8
assert abs(window(good)-window(unweighted))>0.2
assert wrong_units.max()>10*good.max()
```

Actual local execution January 1, 2027 (ET):

```console
$ python qe_dos_weights.py
NumPy 2.3.5; modeled width=0.272114 eV
integrated states: weighted=2.000000000, equal-weight=2.000000000, wrong-width=2.000000000
states <= -0.5 eV: weighted=0.252340, equal-weight=0.500000
peak DOS correct=1.555020, wrong-width=21.157109 states/eV
```

All three modeled spectra conserve total area. The wrong-width distribution nevertheless has a much taller peak, and the weight error changes the area in the lower-energy window. Those are intentionally constructed mathematical differences, not a reported QE artifact or prediction of a material's electronic properties. An acceptance test should include both integrated measures and selected energy-window/shape checks.

## Reproduce the real post-processing on an approved small case

Use an existing converged test calculation whose saved data and expected scientific observables are reviewed. Copy the required parent data into a private working directory using the application's supported method, preserve checksums and configuration, and ensure the upstream SCF/NSCF setup, k-point coverage, occupations and bands are appropriate for the DOS question. Do not write over an accepted electronic calculation, or select a parent run merely because its prefix is convenient.

The following is an illustrative input for `dos.x` 7.5, assuming the approved read-only source has been staged to ./scratch with prefix test_case, and the declared energy interval contains the requested states. Choose energy bounds to fit the actual science. The explicit smearing settings demonstrate the unit policy rather than prescribing a physically optimal value.

```text
&DOS
  prefix = 'test_case'
  outdir = './scratch'
  fildos = 'candidate.dos'
  bz_sum = 'smearing'
  ngauss = 0
  degauss = 0.02
  Emin = -8.0
  Emax = 8.0
  DeltaE = 0.01
/
```

Save as dos.in and, in the isolated staging directory with the pinned QE build, run:

```bash
dos.x < dos.in > dos.log
```

The command was not executed here. Inspect the installed version and logs for successful completion and the actually applied method. Validate the file header and expected columns against the chosen spin/occupation model. Use the exact energy-grid values written by the program when integrating results. Do not infer column meanings for a spin-polarized or noncollinear output from this nonmagnetic toy model, and do not assume a column corresponds to occupation without the appropriate documentation.

First run a fixed accepted baseline and repeat with a candidate rank/pool layout using the identical physical parameters and energy alignment. Check the total states over the represented interval against an expectation derived from the actual band and k-point weights, spin convention and integration method; a finite energy window and Gaussian tails can exclude area. Also check integrated area over predeclared near-edge and wider spectral windows, peak positions and shape deviations appropriate to the method. Use absolute and relative tolerances selected before inspecting candidate results. Repeat with finer output spacing to detect a grid-integration artifact without changing the intended parent physics.

For a separate convergence study, vary k-point grid, band coverage and broadening individually using a consistent parent calculation policy. A finer grid with different k weights, a changed occupation method, or reduced bands describes a different approximation and cannot be treated as a pure performance optimization. If changing tetrahedron methods, validate their specific grid and source requirements separately. Store outputs with distinct generation IDs so no accepted curve is accidentally replaced.

## Measure the useful workflow at fixed accepted spectral fidelity

Separate timing of the electronic calculation, writing/reading saved data, DOS post-processing and result validation. A high processor count can reduce parent diagonalization time while increasing metadata and data movement. Compare identical accepted physical settings at each execution geometry; record QE build, MPI and math libraries, processor/GPU binding where relevant, k grid, bands, spin and saved-data filesystem. For parameter convergence studies, express cost as elapsed time and resources for a converged spectral result, rather than raw k-point tasks per second.

If reconstructing DOS downstream, require a manifest of the complete weighted eigenvalue sets and validate duplicate or missing k-point/band identities before merging. A successful total-area check will not detect every distribution error, as the fixture shows. Record missing work and retries. Do not assume that the number of k-points in irreducible symmetry regions can simply be interpreted as equal physical weights.

Retain the immutable converged parent data, accepted input and DOS output. Quarantine a candidate with incorrect units, incomplete parent state, unverified k-point weighting or a spectral deviation outside the agreed science bound, and rerun using the previous accepted settings. Do not adjust plotting axes or broadening to conceal a failed physics or reproducibility gate.

## Related engineering guides

- [QE MPI pools, FFT and diagonalization](/writing/quantum-espresso-mpi-pools-fft-diagonalization/) explains execution layout for the parent calculation.
- [QE clean walltime stop and restart](/writing/quantum-espresso-clean-stop-walltime-restart/) establishes persisted calculation state.
- [SciPy FFT spectral batches](/writing/scipy-fft-worker-spectral-batch-validation/) addresses another case where numerical convention precedes parallel execution performance.
- [HPC Applications](/applications/) and [Reference Library](/library/) organize additional scientific methods.

Related engineering method: [Quantum ESPRESSO phonons: qualify the acoustic sum-rule correction](/writing/quantum-espresso-phonon-asr-qualification/).
