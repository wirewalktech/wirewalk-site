---
layout: post
title: "NWChem DFT: qualify numerical quadrature by molecular orientation and gradient"
seo_title: "NWChem 7.2.3 DFT Grid and Rotational Gradient Validation"
description: "Test NWChem DFT numerical XC grid convergence with equivalent rotated geometries, mapped gradients and accepted-work cost."
summary: "An executed angular quadrature oracle illustrates why one apparently converged molecular orientation is an insufficient grid acceptance test."
date: "2027-01-02T06:38:36-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/nwchem-dft-quadrature-orientation-qualification/
tags: [NWChem, DFT, Quadrature, Gradients, Electronic Structure, Benchmarking]
content_type: How-to
domain: HPC application performance
application: NWChem
app_family: open-scientific-applications
reference_topics: [applications, benchmarking, parallel-programming, hardware]
---

In molecular DFT, the electronic problem is represented in a chosen basis and the exchange-correlation contribution is evaluated numerically. Tightening the SCF iterations does not remove integration error from a finite quadrature rule. A job may reach a tight iteration tolerance and still produce a geometry-dependent numerical artifact. An isolated molecule under a rigid rotation is a useful control: the physical energy should remain unchanged, and its Cartesian gradient should rotate with its coordinate system. A converged-looking energy in one orientation alone cannot establish the gradient quality required by geometry optimization, vibrational analysis or force-limited workflows.

This commissioning procedure selects [NWChem 7.2.3](https://github.com/nwchemgit/nwchem/releases/tag/v7.2.3-release), not an assertion that this is the latest release. The project-maintained [molecular DFT manual](https://nwchemgit.github.io/Density-Functional-Theory-for-Molecules.html) explains the numerical XC grid, its radial and angular components, the available accuracy keywords, and SCF convergence controls. That manual is rolling documentation; verify its directives against the installed 7.2.3 executable. This is a proposed native acceptance procedure and one independently executed arithmetic fixture. NWChem itself was not run.

## Identify the numerical contracts

The DFT grid choices include `xcoarse`, `coarse`, `medium`, `fine`, `xfine`, and `huge`. The manual describes intended energy integration accuracy for these levels and the empirical tests behind the settings. The tests used LDA calculations on a set of small homonuclear systems; those targets are not universal measured error bounds for arbitrary compositions, functionals or gradient-sensitive workloads. Preserve the separate choices for angular, radial and partitioning schemes: changing those and the grid preset simultaneously does not isolate the reason for a discrepancy.

For the control use a physical system with a fixed geometry, a scalar nonrelativistic energy model without an orientation-dependent external field, and no lab-fixed constraints or environment. Preserve the basis, functional, multiplicity, charge, pseudopotentials or all-electron treatment, and any coupling or dispersion model. Use the same atomic identities and atom order. Avoid orbital occupations that would intentionally change the physical state; a state switch between two SCF solutions must be investigated independently. Choose at least one nonsymmetric test geometry representative of the campaign. A perfectly symmetric test may mask the problem through special numerical arrangements.

Choose a rotational invariance tolerance for absolute energy differences, a separate per-component gradient tolerance, and an observable-specific accuracy criterion such as a reaction-energy difference or a force acceptance threshold in the downstream optimization. Never infer a universal acceptable force error from a total-energy target. Determine suitable limits in the same units as the output, including the distinction between Hartree per bohr gradients and negative gradients reported as forces. The user of the scientific result owns those thresholds.

## Model an integration failure that survives a single orientation

For an independent toy angular integrand, let f(theta, phi)=cos(theta-phi)^6 with theta integrated around a circle and phi the rotation angle. Its exact angular mean is 5/16 for all phi. A uniformly spaced six-node rule aliases the sixth harmonic: for phi=0 it returns a value above the true mean and for phi=pi/6 it returns a value below it. At phi=pi/12 the same coarse rule happens to return the exact mean.

This is deliberately a one-dimensional angular quadrature example. It is not NWChem's Lebedev three-dimensional angular rule, a molecular energy, an XC potential or a predictor of a particular grid preset's errors. Its relevance is that rotational equivalence gives an independent probe when no absolute reference is immediately available. A refinement control can expose the disguised error.

Save as `nwchem_quadrature_fixture.py`. The program uses only standard-library trigonometry and a reference mean derived analytically from the even cosine power.

Local execution, January 2, 2027 (ET):

```python
from math import cos, pi
# Unitless angular toy; average cos(theta)^6 = 5/16.
truth = 5/16
def quadrature(n, rotation):
    return sum(cos(2*pi*j/n-rotation)**6 for j in range(n))/n
for n in (6, 12, 24):
    v = [quadrature(n, a) for a in (0, pi/12, pi/6)]
    print(f"nodes={n:2}: " + " ".join(f"{x:.8f}" for x in v)
          + f" span={max(v)-min(v):.8f}"
          + f" worst_error={max(abs(x-truth) for x in v):.8f}")
assert abs(quadrature(6,0)-truth) > 0.03
assert abs(quadrature(6,pi/6)-truth) > 0.03
assert abs(quadrature(6,pi/12)-truth) < 1e-12
assert all(abs(quadrature(n,a)-truth) < 1e-12
           for n in (12,24) for a in (0,pi/12,pi/6))
print("Single orientation may hide integration error: PASS")
```

```console
$ python nwchem_quadrature_fixture.py
nodes= 6: 0.34375000 0.31250000 0.28125000 span=0.06250000 worst_error=0.03125000
nodes=12: 0.31250000 0.31250000 0.31250000 span=0.00000000 worst_error=0.00000000
nodes=24: 0.31250000 0.31250000 0.31250000 span=0.00000000 worst_error=0.00000000
Single orientation may hide integration error: PASS
```

The middle orientation at six nodes masks the error while the alternatives expose a rotational span of 0.0625. Both finer rules integrate this particular input to the displayed precision. Neither refinement counts nor error figures should be translated into NWChem grid settings. A meaningful target test measures the solver's actual energies and gradients.

## Build a controlled native input matrix

Choose a known-good NWChem input that already evaluates the molecular energy and gradient with an explicitly fixed XC functional. Record its database/restart policy, basis libraries and actual linked executable. For each tested orientation use a new private working directory with a separate database and scratch area. Do not run simultaneous trials against a shared `start` name on an overlapping scratch volume. A stale orbital vector or an accidental restart can undermine a grid comparison just as effectively as changing the basis.

The [GEOMETRY directive](https://nwchemgit.github.io/Geometry.html) documents options for centering, automatic symmetry and internal coordinate generation. For a no-field rotated control, use the following proposed top-level structure, inserting identical atom labels and explicitly transformed Cartesian coordinates for each independent input, before the application's existing basis and DFT setup. Check that the actual printed orientation is retained. Do not rely on a parser or automatic symmetry handling preserving a rotation.

```text
geometry units angstrom nocenter noautosym noautoz
  symmetry c1
  # Insert independently generated Cartesian atoms, one per line.
end
```

Use only the installed executable's validated options; the line with a comment is a placeholder, not a runnable molecule. Derive proper rotations with orthogonal matrices R (determinant +1), using a fixed center and x_rot=R x + t for column coordinates; if rotating about a nonzero center, use the appropriate translation. Confirm atom order, all interatomic distances and known input invariants to the desired numerical precision. Under rotational equivalence the rotated Cartesian gradients can be mapped back to the initial orientation as R-transpose times the gradient vector. Verify printed gradient coordinates and output units before applying this transform. If the executable changes orientation during setup, recover the actual coordinate relation or reject the test as ambiguous.

Inside the existing DFT block set one grid keyword at a time. For example, replace the grid directive with `grid fine` or `grid xfine`, maintaining the same convergence and quadrature-family policies. The documented [TASK directive](https://nwchemgit.github.io/TASK.html) accepts a gradient operation; use `task dft gradient` for the single-geometry calculation after the input has been configured. Do not use a geometry optimizer to obtain the comparison gradient, since it may change the geometry from one trial to the next. The exact supported analytical or numerical gradient route depends on the selected method; record any additional evaluations or differences in task implementation.

Run a first orientation with several grid choices from the current accepted setting through finer candidates. Repeat each at additional rotations not sharing a symmetry axis. Capture the SCF energy, convergence indicators, final gradient components by atom, actually used grid policy and timing. Retain all failed calculations. It is not enough for energies to print identical rounded digits: compare enough precision to support the declared limits and include the largest absolute mapped-gradient component difference and aggregate norm. Use a separately refined grid reference at the same geometry and rotation. A rotation-invariant but inaccurate energy is still an error, as is a gradient discrepancy between two independently refined grids that happen to have stable orientation spans.

## Separate grid error from SCF and operational effects

For a failed case repeat the same grid and orientation while tightening the approved SCF settings; the DFT manual distinguishes energy, density matrix and orbital-gradient convergence measures. Record the actual converged state and occupations. If limits are reached, carry the run forward as invalid rather than interpreting an iteration-limited result as a grid failure. Compare cold starts to determine whether a rotated geometry leads the SCF procedure into another solution branch. Do not tune each individual angle differently to manufacture agreement. A root or symmetry change can require a scientific adjudication and a different test.

Once the approved grid policy passes at the selected precision, repeat the actual target workload at several approved rank counts and placements. Measure total accepted job wall time and peak memory, including restart and gradient work. The selected quadrature changes both numerical cost and potentially SCF behavior. Record the realized iteration counts, quadrature settings, matrix/library versions, MPI placement, thread settings, and scratch paths; do not compare a coarse-grid energy-only run to a fine-grid gradient run. A useful metric for a conformer ensemble is accepted geometries per allocation-hour alongside the distribution of actual job durations; incomplete or inaccurate geometries do not contribute.

For a procurement gate, preselect representative systems across the chemistry range of interest and retain rejected cases. If a grid cannot fit the staging memory or allocation envelope, keep the previously qualified scientific settings and adjust the architecture or jobs-per-node policy instead; an under-resolved potential energy surface is not a speedup. Preserve the original input, basis and executable as a rollback point. Only the local mathematical control produced actual numbers here, so the article does not establish native NWChem performance, integration error levels or minimum node counts.

## Related reading

- [NWChem Global Arrays memory budget](/writing/nwchem-global-array-memory-rank-budget/) — account separately for runtime memory after qualifying the numerical work.
- [SIESTA real-space grid and force validation](/writing/siesta-mesh-cutoff-eggbox-force-qualification/) — a different representation and symmetry control; do not equate its grid cutoff to NWChem presets.
- [CP2K analytical gradient and force validation](/writing/cp2k-force-central-difference-qualification/) — another independent approach to validating a derivative observable.
