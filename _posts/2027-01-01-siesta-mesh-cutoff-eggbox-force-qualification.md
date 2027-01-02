---
layout: post
title: "SIESTA: test real-space grid translation error before buying faster solver capacity"
seo_title: "SIESTA 5.4 Mesh Cutoff and Eggbox Force Validation"
description: "Qualify SIESTA mesh cutoff using periodic translations, force consistency, SCF convergence and accepted-result resource cost before MPI scaling."
summary: "A total-energy plateau can conceal grid-related force errors. Choose the mesh using translational invariance, not runtime alone."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/siesta-mesh-cutoff-eggbox-force-qualification/
tags: [SIESTA, Electronic Structure, DFT, Mesh Cutoff, MPI, Force Accuracy]
content_type: How-to
domain: HPC application performance
application: SIESTA
app_family: open-scientific-applications
reference_topics: [applications, benchmarking, hardware, parallel-programming]
---

A faster electronic-structure calculation is only useful if the numerical approximation preserves the observable being studied. For SIESTA, an apparently stable total energy at one geometry does not necessarily mean that the real-space integration mesh is sufficiently fine for force-based relaxations or vibrational calculations. The most informative pre-benchmark experiment can be translating an unchanged periodic system relative to the mesh, not adding another MPI node.

This commissioning procedure targets SIESTA 5.4, referencing its [official versioned input manual](https://docs.siesta-project.org/projects/siesta/en/5.4/reference/siesta.html#the-real-space-grid-and-the-eggbox-effect), including the real-space grid and eggbox discussion, Mesh.Cutoff, Mesh.Sizes and Grid.CellSampling. The manual was checked January 1, 2027. No SIESTA solver or cluster was available for execution. The only measured computation here was a small standalone arithmetic correctness fixture using synthetic force values.

## Test translational invariance, not a new material

An atomically equivalent periodic translation must retain the same geometry and physical system. A finite numerical mesh can break that symmetry: shifting atoms relative to grid points changes the sampled representation, leading to periodic energy and force variation. SIESTA's documentation calls this the eggbox effect and notes particular implications for force-based structure optimization and vibrational calculations.

Begin with an already accepted static periodic calculation. Choose a case without external spatial potentials, constraints relative to fixed coordinates, or other translation-dependent physics. Keep the cell and every actual relative atomic coordinate fixed; move all atoms together and wrap positions consistently into the periodic cell. For a nonorthogonal cell, express the translation in lattice-vector coordinates, not by approximating Cartesian spacing. The goal is to compare symmetry-equivalent configurations without changing their nearest-neighbor geometry.

Use an identical basis, pseudopotential, orbital filtering, XC functional, spin configuration, k-point mesh, smearing, SCF mixing and convergence policy. A systematic change to the basis simultaneously with the grid would make the cause of any difference ambiguous; the 5.4 manual explicitly warns about mixing basis filtering changes with mesh-cutoff convergence. Set the filtering policy to a fixed scientifically justified value and retain it across mesh trials.

Record binary version, MPI and linear-algebra library builds, rank/thread placement, requested Mesh.Cutoff and actual grid dimensions printed by SIESTA. If the input manually sets Mesh.Sizes, it can take precedence over Mesh.Cutoff; in that case remove it for an automatic-cutoff comparison or qualify the manual-grid family separately. A different printed mesh at the same requested cutoff must be treated as a different configuration.

## Construct translation trials and check each result

Run at several explicit cutoff candidates centered around the current validated setting, progressing to a finer mesh. These FDF fragments illustrate two proposed test variations, not universal recommended mesh values; use a scientist-approved range for the selected pseudopotential and basis.

```text
Mesh.Cutoff 300 Ry
```

```text
Mesh.Cutoff 400 Ry
```

For each cutoff first run an unshifted geometry and obtain the actual grid counts along each lattice vector. If the grid has `n_a` divisions along vector a, build translated copies at fractional offsets `j/(8n_a)` for j=0...7. Repeat independently along the other lattice vectors. This samples one mesh-cell period without changing the physical cell or distances. Add combined-direction offsets for a workload sensitive to multi-dimensional coupling. For each translated geometry confirm species, atom ordering, cell and pair-distance invariants before computing forces. Keep geometry optimization disabled; do not move individual atoms to chase a lower discrete-grid energy.

Record the converged total energy and each atom's Cartesian force components under its original identity, plus SCF iteration count, actual grid dimensions and timing. Preserve all failures and reject configurations with an unconverged run. Wrap coordinates only because the cell is periodic; when inspecting forces, compare them in the same Cartesian frame. The force outputs may be nonzero for a physical configuration that is not at equilibrium, so test *differences* between equivalent translations, not whether each force is nearly zero.

An accepted test checks both the energy range across translated geometries and the maximum component-wise force difference relative to the unshifted reference. Select absolute tolerances in eV or other consistent units based on the final observable, not a fixed percentage of the total electronic energy. Numerical energy convergence often uses an energy per atom where appropriate; a local force error still requires per-atom inspection.

## Reproducible arithmetic check

The following synthetic fixture demonstrates why the two gates must be independent. The arrays represent four one-dimensional force-component deviations in eV/angstrom from a reference, not the output of SIESTA. A small artificial energy span does not allow a force gate to be bypassed.

```python
energy = [-20.0000, -20.0001, -20.0000, -20.0001]
forces = [0.000, 0.010, -0.012, 0.008]
energy_span = max(energy) - min(energy)
force_max = max(abs(f - forces[0]) for f in forces)
energy_gate = energy_span <= 0.001
force_gate = force_max <= 0.005
print(f"Energy span: {energy_span:.4f} eV")
print(f"Force deviation: {force_max:.3f} eV/angstrom")
print(f"Gates: energy={energy_gate}, force={force_gate}")
assert energy_gate and not force_gate
```

The local Python run returned:

```text
Energy span: 0.0001 eV
Force deviation: 0.012 eV/angstrom
Gates: energy=True, force=False
```

The numerical values and tolerances are illustrative. In production apply the comparison to all retained atom/component values from each actual converged calculation and reject missing, nonfinite, or reordered results rather than dropping them.

## Measure valid scaling at the eligible mesh

Only after the translation and scientific-reference tests pass, run the exact accepted FDF and pseudopotential set under alternative MPI layouts. For an approved four-rank, one-thread-per-rank staging run, the SIESTA manual's documented positional FDF input form allows:

```bash
cd mesh-accepted-r04
export OMP_NUM_THREADS=1
/usr/bin/time -p mpiexec -n 4 siesta RUN.fdf > RUN.out 2> elapsed.txt
```

Use fresh isolated working directories and archive any density-matrix or restart files from previous tests. If using a saved density matrix, compare a controlled common starting state independently of cold starts; otherwise an apparently faster fine mesh might simply have a better guess. A higher mesh may increase memory footprint, grid/FFT work and communication; the actual ranking across rank counts depends on the build, cell, chemistry and solver choice.

Capture both wall time and allocated core-hours for each accepted static result. For relaxation, measure successful complete optimization at the chosen force threshold, including all electronic iterations for every ionic step; a faster coarse step may require more geometry iterations if the force noise disrupts the optimizer. For vibrational work, qualify the relevant frequency or finite-displacement derivative agreement after the static gates, not merely the unshifted energy.

If all translation tests fail, do not decide that the network or CPU is slow. Investigate the real-space representation and pseudopotential/basis combination, then verify any filtering or Grid.CellSampling change as a distinct scientific configuration. Restore the last validated mesh, basis and settings if a new profile fails. More details on controlled architecture comparisons appear in the [scientific application collection](/applications/open-scientific-applications/) and the [Quantum ESPRESSO MPI decomposition guide](/writing/quantum-espresso-mpi-pools-fft-diagonalization/). This SIESTA procedure is specifically a grid-resolution correctness gate before HPC scaling, not a universal cutoff prescription.

Related engineering method: [SIESTA k-point sampling: qualify reciprocal-space coverage and integrated observables](/writing/siesta-kpoint-sampling-coverage-qualification/).
