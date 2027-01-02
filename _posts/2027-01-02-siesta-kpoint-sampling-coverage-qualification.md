---
layout: post
title: "SIESTA k-point sampling: qualify reciprocal-space coverage and integrated observables"
seo_title: "SIESTA 5.4 K-Point Grid and Offset Convergence"
description: "Qualify SIESTA k-point mesh density, displacement, symmetry-point inclusion and electronic observables before MPI scaling."
summary: "A reciprocal-space sampling control shows why including a required high-symmetry point and converging an integral are independent tests."
date: "2027-01-02T06:38:36-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/siesta-kpoint-sampling-coverage-qualification/
tags: [SIESTA, DFT, Electronic Structure, Brillouin Zone, K-points, Benchmarking]
content_type: How-to
domain: HPC application performance
application: SIESTA
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, hardware]
---

A cluster proposal that assumes one electronic-structure job has a fixed cost per atom can miss a major source of resource consumption: the reciprocal-space sampling needed for the actual material. More points can alter both numerical integration and the sampled eigenvalue extrema. Two meshes that contain the same number of points can include different physically important states. If a calculation is run just to produce a visually plausible dispersion plot, or if its Fermi level moves with the mesh, a short self-consistent run on a sparse grid may count as a completed simulation but fail the scientific requirement.

The [SIESTA 5.4 input manual](https://docs.siesta-project.org/projects/siesta/en/5.4/reference/siesta.html#fdfparam-kgrid-monkhorstpack) describes the integer grid matrix and displacement vector, and a [versioned k-point convergence tutorial](https://docs.siesta-project.org/projects/siesta/en/5.4/tutorials/basic/kpoint-convergence/index.html) demonstrates a particularly useful graphene control: an unshifted grid divisible by three samples a specified K point whereas a four-by-four mesh does not. The procedure here is limited to a fixed-cell diagonalization calculation with a validated basis and mesh; it is not a material-specific recommendation for smearing or numerical resolution. No SIESTA calculation was run locally. The only local execution is a mathematical sampling control.

## Declare the scientific requirements separately

Choose a validated input from the actual campaign, with the same pseudopotentials, basis, real-space integration mesh, XC functional, electronic temperature and spin treatment. Keep geometry and unit cell fixed for all sampling trials. Mixing changes to the basis, electronic temperature, real-space cutoff or cell shape makes it impossible to identify which change governs the observed outcome. If a selected calculation uses the order-N solution method instead of diagonalization, do not extrapolate this input procedure.

Before running, specify the reciprocal basis convention and the target observables. For a periodic solid, these could include energy differences between equivalent jobs, stress components, band gap or Fermi-level alignment, occupation near an extremum, and an integrated density-of-states window. An energy difference between two structures must compare equivalent sampling policies for both structures and pass the scientist-approved difference tolerance, not just each absolute energy's rounded output. A state-specific analysis may also require explicit inclusion of a particular k-vector. Use the symmetry and coordinate convention of the actual cell; the graphene point below is not a universal condition for every triangular, rectangular or supercell lattice.

For diagonalization, the manual defines the grid as the reciprocal unit cell of an integer real-space sampling supercell; its rows are decompositions of the supercell vectors. Restrict this first test to a positive diagonal integer matrix. For the simple unshifted grid this produces uniform fractions of reciprocal vectors in the sampling directions. Leave the nonperiodic direction at one point, with zero displacement, for this chosen two-dimensional tutorial system; other periodicity requires its own sampling design. The versioned manual also states that the explicit block overrides the automatic length-based `kgrid.Cutoff`. Remove unrelated or duplicate mesh definitions and inspect the actually printed grid before benchmarking.

## Sampling identity is not numerical integration

In a reciprocal coordinate system where the target is (1/3, 1/3, 0), a regular axis with n divisions and zero offset contains the one-third coordinate when n is divisible by three. A half-step shift translates every mesh point by half a sampling interval. At n=6 this moves the closest coordinate one twelfth of a reciprocal lattice period from the target. In this example the shifted grid has the same number of pre-reduction points, but no longer covers the target exactly.

This is a *coverage* property, not a statement about integration accuracy. For the independent analytic periodic function f(k)=cos(12 pi kx)+cos(12 pi ky), the exact unit-square mean is zero. A uniformly sampled grid of three or six unshifted points per axis aliases that oscillation to a constant positive value; the corresponding shifted six-point grid aliases it to a negative value. A four-point grid integrates this particular function even though it misses the target coordinate. The argument demonstrates why increasing mesh size does not guarantee monotonic convergence, and why an eigenstate check and a quadrature check cannot substitute for each other.

Save this standard-library fixture as `siesta_kgrid_fixture.py`. The rational index arithmetic is exact; the integration check uses floating-point trigonometry with a fixed tolerance. The integrand is unitless and synthetic: it is not a SIESTA energy or DOS spectrum.

Local execution, January 2, 2027 (ET):

```python
from fractions import Fraction as Q
from math import cos, pi
target = Q(1, 3)
def distance(x, y):
    d = abs(x-y) % 1
    return min(d, 1-d)
def assess(n, shift):
    axis = [((Q(j)+shift)/n) % 1 for j in range(n)]
    nearest = min(distance(q, target) for q in axis)
    # Independent, unitless periodic test integrand, exact mean zero.
    samples = [cos(12*pi*float(x)) + cos(12*pi*float(y))
               for x in axis for y in axis]
    return nearest, sum(samples)/len(samples)
cases = [(3,Q(0)), (4,Q(0)), (6,Q(0)), (6,Q(1,2)), (12,Q(0))]
for n, shift in cases:
    miss, mean = assess(n, shift)
    print(f"{n}x{n}x1 shift={shift}: contains_K={miss==0} "
          f"axis_miss={miss} mean={mean:.6f}")
assert assess(3,Q(0))[0] == 0 and assess(6,Q(0))[0] == 0
assert assess(6,Q(1,2))[0] == Q(1,12)
assert abs(assess(3,Q(0))[1]-2) < 1e-12
assert abs(assess(6,Q(1,2))[1]+2) < 1e-12
assert abs(assess(12,Q(0))[1]) < 1e-12
assert abs(assess(4,Q(0))[1]) < 1e-12 and assess(4,Q(0))[0] != 0
print("Coverage and quadrature gates independent: PASS")
```

```console
$ python siesta_kgrid_fixture.py
3x3x1 shift=0: contains_K=True axis_miss=0 mean=2.000000
4x4x1 shift=0: contains_K=False axis_miss=1/12 mean=0.000000
6x6x1 shift=0: contains_K=True axis_miss=0 mean=2.000000
6x6x1 shift=1/2: contains_K=False axis_miss=1/12 mean=-2.000000
12x12x1 shift=0: contains_K=True axis_miss=0 mean=0.000000
Coverage and quadrature gates independent: PASS
```

The four-point result satisfies the toy integration test and fails the target coverage test; the three-point result does the opposite. The twelve-point result succeeds for both. This test neither establishes the appropriate grid for graphene nor models SIESTA's symmetry-reduced mesh, k-point weight construction or occupations. Its purpose is to expose a logical assumption before testing on the target binary.

## Run a native mesh and offset matrix

Copy a known-valid, public staging graphene input into isolated run directories. Inspect the target binary's version and compiled numerical dependencies. The manual uses the following FDF spelling; replace only the old k-grid definition in each copy. These are proposed documentation-derived variations for the tutorial cell, not generated input for a production calculation.

```text
%block kgrid.MonkhorstPack
  6  0  0  0.0
  0  6  0  0.0
  0  0  1  0.0
%endblock kgrid.MonkhorstPack
```

Build independent variants with lateral dimensions 3, 4, 6, 9, 12 and successive finer choices that remain within the approved staging allocation. Test half-step displacement in the two periodic directions as a separately identified trial for the six-point and selected finer grid. With the explicit block use the actual k-point coordinates to verify the target coverage, not just the input size. Warn or hold on a displacement the binary marks invalid. The manual describes 0.0 and 0.5 as usual choices; an optimal displacement is problem dependent and a warning or changed symmetry reduction requires inspection rather than automatic acceptance.

Run each input from a new location, retaining the original pseudopotential checksums and basis. Keep the startup density-matrix policy identical: either all calculations start cold or all start from the same documented eligible restart state. Reusing a converged density matrix from one mesh can be a valuable separate workflow, but is not an apples-to-apples cold-start timing. Capture stdout, output data and actual exit code for every job, confirm SCF convergence, and record effective grid, number of computed k-points and weights. The tutorial notes that the .KP coordinates are Cartesian, not fractional reciprocal coordinates; transform them using the actual reciprocal vectors and confirm their units. Convert a target point with the proper physical reciprocal basis before comparing distances modulo reciprocal lattice vectors. Preserve the unreduced target-star definition when comparing a symmetry-reduced list; an equivalent representative may be folded into another location.

Use a separately accepted dense path or dense grid to check band extrema or DOS. The same tutorial describes a distinct `PDOS.kgrid_Monkhorst_Pack` used with `ProjectedDensityOfStates`, independent of the SCF mesh. Design the workflow in two phases: qualify the self-consistent observables at their required sampling, then qualify the spectral analysis mesh at fixed accepted electronic state. A dense plotted DOS does not retroactively qualify an insufficient SCF integration. Conversely the appearance of a high-symmetry band crossing does not establish the accuracy of its integrated charge. Fix spectrum broadening, energy reference and interval when comparing spectral features or integrated areas.

## Compare acquired resources only after acceptance

Make a ledger with input cell, reciprocal basis, mesh matrix and shift, printed k-point count, weights, SCF log, occupation/smearing settings, relevant observables and their errors relative to a declared finer reference. Mark target-star coverage and integrated-observable convergence as separate gates. Use a third check for scientific invariance under the intended symmetry; if energy difference or stress is the requested result, check it explicitly. Refine and reverse the order of mesh trials to guard against accidental reuse of output. A plateau between two meshes sharing an alias or having similar symmetry is not proof of convergence; use an additional refinement and displacement sensitivity where scientifically meaningful.

After admission, measure elapsed accepted SCF work, iteration count, memory high-water mark, actual MPI rank and thread placement, and the time needed for independent DOS or band evaluation. Compare like-for-like accepted observables across node layouts, with effective k-point counts and numerical settings unchanged. For a workflow dominated by diagonalization and k-point sampling, finer accepted input can shift the entire memory and communication budget, not just multiply compute time by an integer. The resource comparison should distinguish within-job acceleration from concurrent throughput over many accepted material inputs; the same allocation may be better used in one mode or the other.

If a faster layout only succeeds by reducing coverage or changing the electronic state, it is not an accepted alternative. If a dense mesh exceeds memory or wall-time policy, preserve the scientifically accepted mesh and tune the rank/thread placement, eligible solver build or workflow scheduling separately. Roll back by retaining the previously qualified input and binary, and repeat the actual acceptance roster before changing any default. No measured target speedup, native SCF result or hardware requirement is asserted from the toy calculation.

## Related reading

- [SIESTA real-space grid translation and force validation](/writing/siesta-mesh-cutoff-eggbox-force-qualification/) — qualify the separate real-space discretization before this reciprocal-space test.
- [Quantum ESPRESSO MPI pools and FFT diagonalization](/writing/quantum-espresso-mpi-pools-fft-diagonalization/) — another electronic-structure workload decomposition, with its own software model.
- [Quantum ESPRESSO DOS integration unit qualification](/writing/quantum-espresso-dos-integration-unit-qualification/) — distinguish output normalization from a spectral plot.
