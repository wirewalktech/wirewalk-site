---
layout: post
title: "CP2K forces: qualify analytical gradients with paired coordinate perturbations"
seo_title: "CP2K 2025.2 Energy Force: Central-Difference Gradient Qualification"
description: "Use central energy differences, explicit coordinate and force units, SCF convergence controls and displacement refinement to qualify CP2K forces before scaling."
summary: "An executed synthetic energy model detects reversed force sign, second-order truncation and cancellation caused by rounded energies."
date: "2027-01-02T05:38:44-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/cp2k-force-central-difference-qualification/
tags: [CP2K, Electronic Structure, Forces, Numerical Differentiation, MPI, Benchmarking]
content_type: How-to
domain: HPC application performance
application: CP2K
app_family: open-scientific-applications
reference_topics: [applications, parallel-programming, benchmarking, reliability]
---

An electronic-structure implementation can agree on the energy of a reference geometry and still disagree on the forces needed for molecular dynamics or structural optimization. Accelerated libraries, self-consistent-field (SCF) convergence settings and discretization choices affect that comparison differently. A force residual can also come from an invalid test: displacement units do not match the units of the reported forces, geometry changed in an uncontrolled way, energy output was rounded, or the two displaced calculations reached different electronic states. The aim is to qualify the numerical contract first, then price the accepted workload.

CP2K 2025.2 documents `GLOBAL / RUN_TYPE ENERGY_FORCE` in the [GLOBAL input reference](https://manual.cp2k.org/cp2k-2025_2-branch/CP2K_INPUT/GLOBAL.html). The [FORCE_EVAL / PRINT / FORCES reference](https://manual.cp2k.org/cp2k-2025_2-branch/CP2K_INPUT/FORCE_EVAL/PRINT/FORCES.html) describes the force print unit, number of output digits and output destination; the default force unit is hartree/bohr. The [SUBSYS / COORD reference](https://manual.cp2k.org/cp2k-2025_2-branch/CP2K_INPUT/FORCE_EVAL/SUBSYS/COORD.html) defines the input coordinate unit. This guide tests one Cartesian force component in a fixed cell and a fixed electronic-structure model, without restraints or geometry relaxation. The executed local fixture is a scalar synthetic energy, not CP2K or a density-functional calculation.

## Require the same energy functional and displacement coordinate

A force on one coordinate x at a fixed geometry is minus the derivative of the corresponding total energy E with respect to x. For smooth E, a centered finite difference is an estimate of the force:

```text
F(x;h) = -(E(x+h) - E(x-h)) / (2*h)
```

All coordinates other than the chosen Cartesian component must remain fixed, including the cell, atomic order and which electronic degrees of freedom are optimized. Check that the force being compared is the derivative of the same energy functional: an externally constrained coordinate, additional force field, charged cell correction or free-energy term may change the eligible comparison. Do not claim applicability to arbitrary CP2K methods or ensembles. Start with a small, supported fixed-cell model with stable electronic state and no additional bias or restraints. Extend to other configurations only after documenting their energy/force relationship and boundary conditions.

Use a single unit convention for data reduction. If E is in hartree and h in bohr, the derivative is in hartree/bohr. When the coordinate input is in angstrom but the reported force is in hartree/bohr, convert the displacement using an agreed physical constant or set the input unit to bohr explicitly for a separate, verified case. Do not rely on a viewer assuming its default coordinate unit, and do not feed scaled or fractional coordinates to a Cartesian derivative. Record units on every manifest field and preserve the original input as well as any converted coordinates. The reference force print key accepts a specified unit but warns that it does not validate the unit's physical meaningfulness: admission logic must provide that check.

## Execute a manufactured force oracle and cancellation control

Choose a smooth synthetic energy with a quadratic and quartic term, in hartree, for a coordinate in bohr. Its analytic derivative is known exactly; adding a constant baseline emulates the fact that the desired energy difference may be small relative to total energy. A central difference on this model has a truncation error that approaches zero quadratically with displacement size before finite arithmetic or output rounding becomes dominant.

Save the following as `cp2k_force_fd_fixture.py`. It does not import CP2K or model its SCF procedure.

```python
# Synthetic scalar energy in hartree, coordinate in bohr.
def E(x):
    return -7 + 0.5 * 2 * x*x + 0.3 * x**4
x = 0.7
analytic = -2*x - 1.2*x**3
print(f"Analytic force={analytic:.7f} hartree/bohr")
errors = []
for h in (0.1, 0.05, 0.025):
    derivative = -(E(x+h)-E(x-h))/(2*h)
    err = abs(derivative-analytic)
    errors.append(err)
    print(f"h={h:.3f}, FD force={derivative:.7f}, abs error={err:.7f}")
assert all(abs(errors[i]/errors[i+1]-4) < 1e-7 for i in range(2))
bad = -analytic
assert abs(bad-analytic) > 3
# Simulated output rounding, not CP2K's actual output precision.
h = 1e-7
rounded = -(round(E(x+h),6)-round(E(x-h),6))/(2*h)
assert rounded == 0
print(f"Rounded energies at h={h:g}: FD force={rounded:.1f}")
print("h^2 truncation, reversed-sign and lost-digit controls: PASS")
```

```console
$ python cp2k_force_fd_fixture.py
Analytic force=-1.8116000 hartree/bohr
h=0.100, FD force=-1.8200000, abs error=0.0084000
h=0.050, FD force=-1.8137000, abs error=0.0021000
h=0.025, FD force=-1.8121250, abs error=0.0005250
Rounded energies at h=1e-07: FD force=-0.0
h^2 truncation, reversed-sign and lost-digit controls: PASS
```

The first three paired differences show the expected reduction in truncation error when the displacement halves. The deliberate reversed force changes the sign and is rejected. In the separate rounding control, a very small displacement produces identical six-decimal rounded energies, so the derivative estimate is zero even though the true force is nonzero. This arbitrary rounding is a synthetic control, not a claim about CP2K's actual energy precision. The central differences here are calculated from a smooth analytic model and are not measured quantum-chemistry results.

This also explains why a single very small h may be worse than a coarser one. Independent energy uncertainty of at most epsilon per displaced evaluation gives a conservative difference error of epsilon/h. Actual solver and discretization errors can be correlated, and an SCF stopping criterion is not itself a certified bound on energy error. Treat epsilon as a planning variable unless measured or otherwise justified. Refinement should reveal a stable interval where truncation and numerical noise permit a meaningful comparison.

## Configure the native three-point qualification

Work in an approved staging allocation. Begin with copies of a previously working CP2K input and verified data files, not a production trajectory. Pick a coordinate on an atom for which the target reference force is meaningfully nonzero. Also plan near-zero components with an absolute tolerance rather than dividing by their nominal magnitude. Record the executable identity, CP2K version/build, MPI/OpenMP resources, compiler, accelerator runtime, pseudopotentials, basis, cell, boundary conditions and numerical controls. A native comparison requires the complete physical input; the fragment below shows only the relevant documented selection:

```text
&GLOBAL
  RUN_TYPE ENERGY_FORCE
  PROJECT force_audit
&END GLOBAL

# Insert within the existing FORCE_EVAL section:
&PRINT
  &FORCES ON
    FORCE_UNIT hartree/bohr
    NDIGITS 12
    FILENAME __STD_OUT__
  &END FORCES
&END PRINT
```

Ensure the existing case's coordinate section declares its intended unit. If using `UNIT bohr` for a Cartesian perturbation, convert all coordinates first, validate unchanged geometry numerically, keep scaled coordinates disabled, and retain the fixed cell representation. The input reference documents coordinate options including `SCALED` and `UNIT`; consult them rather than blindly editing the input. The print digit setting is for force output, not assurance of enough energy digits or SCF accuracy. Confirm that the force table identifies the component and that the corresponding energy is the one in the accepted force comparison contract.

Construct the center, plus and minus inputs in three distinct directories, using the same atom identity within the same ordered coordinate table. Store the numeric coordinate delta and input checksums. Repeat for h/2 and h/4 as appropriate for the physical model. Prevent file identity collisions and shared mutable restart writes; each case should either initialize identically from a documented compatible immutable starting state or use a validated equivalent initialization path. Do not carry wavefunction state from plus to minus as an uncontrolled optimization. Retain the raw energies, force tables, SCF convergence messages, exit status and exact input for every calculation. The [SCF reference](https://manual.cp2k.org/cp2k-2025_2-branch/CP2K_INPUT/FORCE_EVAL/DFT/SCF.html) documents numerical controls including EPS_SCF; record them and observe the actual convergence rather than assuming a requested tolerance certifies the energy difference.

For each h, calculate the derivative estimate from unrounded values at the available output precision. If the center and paired calculations do not converge to the intended state, reject that triplet. Investigate whether switching electronic branch, periodic-image convention, grid sensitivity, basis or insufficient SCF convergence is responsible for unstable estimates. Repeat with tighter numerics in a fresh staging directory, retaining the baseline. Do not adjust a force sign or use the absolute magnitude to hide disagreement.

## Accept workloads on accuracy before resources

Predeclare an absolute force error appropriate for the scientific workflow, plus a relative threshold where the force is appreciably nonzero. Require the signed force, paired energy estimate, units and component identity to agree within the declared tolerance in a stable displacement interval. Add positive and negative controls: an intentionally reversed sign should fail, a deliberately mismatched coordinate should fail, and symmetry-related near-zero components should be handled with absolute error. A force qualified at one geometry does not certify a trajectory; repeat on representative geometries, including the high-curvature states and boundary cases relevant to the actual downstream integrator.

For a CPU/GPU comparison, use the same accepted model and convergence settings. Retain per-calculation SCF iterations, energy and force agreement, maximum errors, wall time and rank/thread binding. Separate one-time setup, repeated SCF effort and force evaluation. A faster force-only path is not useful if force errors require a tighter electronic tolerance that raises end-to-end cost. The replicated three-point experiment is a qualification workload, not a recommendation to pay for redundant energy calculations at every production step.

Use [CP2K orbital-transformation preconditioner qualification](/writing/cp2k-ot-preconditioner-convergence-cost/) to assess subsequent solver changes and [CP2K DBCSR and GPU NUMA binding](/writing/cp2k-dbcsr-gpu-numa-binding-benchmark/) to plan controlled placement measurements. If any gate fails, restore the last qualified input and numerical configuration, verify the original checksum and rerun the baseline; keep failures for diagnosis. The local fixture proves finite-difference arithmetic and detection of deliberate faults only. Native CP2K accuracy and performance remain unmeasured until the exact tests are executed on the intended installation.
