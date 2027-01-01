---
layout: post
title: "Ansys Mechanical pre-stressed modal analysis: verify the selected load state before parallel extraction"
seo_title: "Ansys Mechanical Pre-Stress Modal Load-Step Validation"
description: "Qualify Mechanical 2025 R2 pre-stressed modal restart selection with a tensile beam reference, load-state evidence, mode identity and scalable workflow timing."
summary: "Test how static tension changes modal frequencies and ensure a distributed modal solve consumes the intended load step rather than a different or stale result."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ansys-mechanical-prestress-modal-state-qualification/
tags: [Ansys Mechanical, Modal Analysis, Prestress, Finite Elements, HPC, Verification]
content_type: How-to
domain: HPC application performance
application: Ansys Mechanical
app_family: commercial-simulation
---

A modal extraction may be run after an expensive nonlinear static solve to incorporate the stiffness associated with the operating load. Selecting the wrong static load step silently changes the eigenproblem. In a cluster workflow the failure is especially expensive: a modal result may be physically plausible yet belong to an earlier preload; a different scratch path may contain incompatible or stale upstream files. The benchmark must identify which state was actually transferred before comparing hardware performance.

This guide is scoped to Ansys Mechanical 2025 R2 and its supported Mechanical solver. The [Modal Analysis help](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/wb_sim/ds_modal_analysis_type.html) describes the upstream Static Structural link, reuse of support conditions and the ability to initiate from available restart states, with the last available solve point normally selected by default. The [Pre-Stress object reference](https://ansyshelp.ansys.com/public/views/secured/corp/v252/en/mech_obj/ds_pre_stress_o_r.html) documents requested load step/time and the reported load step, substep and time. It also identifies load-control and contact choices for the resulting perturbation analysis. Treat those settings as a physical-model contract; do not substitute a different contact state or assume that a requested numerical time exactly identifies the previously saved base state. The vendor software was unavailable locally; the Workbench steps below are documented, unexecuted proposals. Independent classical beam arithmetic was executed, not finite-element or cluster performance tests.

## Establish the beam physics and mode identity

For a slender uniform, simply supported Euler-Bernoulli beam with small transverse deflection and constant axial tensile force P, the nth planar bending frequency is

`f_n = sqrt((EI*(n*pi/L)^4 + P*(n*pi/L)^2)/(rho*A))/(2*pi)`.

Here E is Young's modulus, I the area moment of inertia for the bending plane, L span, rho density and A cross-sectional area. A positive tensile load raises these ideal frequencies. This formula follows from the bending and axial-force contributions to the transverse vibration equation; it is a reference for small strains and an ideal support/load configuration, not for spinning, contact-rich or curved thick-beam structures.

Choose L=1 m, width b=0.02 m, depth h=0.01 m, E=200 GPa and rho=7800 kg/m3. A=b*h; I=b*h^3/12 for deflection in the depth direction. Consider P=0, 1000 and 2000 N. The peak nominal axial stress is 10 MPa and nominal strain is 5e-5; the small-strain reference is plausible. The beam has a rectangular cross section, so the two bending planes have different moments of inertia (do not simply compare global mode number one or two in a general 3D extraction). The reference code verifies the expected frequency shifts in the selected plane:

```python
import math
L,b,h,E,rho = 1.0, .02, .01, 200e9, 7800.
A, I = b*h, b*h**3/12
def freq(n,P):
    k=n*math.pi/L
    return math.sqrt((E*I*k**4+P*k*k)/(rho*A))/(2*math.pi)
assert math.isclose(2000/A,1.0e7)
for n in (1,2,3):
    f0,f1,f2=[freq(n,p) for p in (0.,1000.,2000.)]
    assert f0<f1<f2
    assert math.isclose(f2*f2-f0*f0,2*(f1*f1-f0*f0),
                        rel_tol=1e-12)
    print(f"plane mode {n}: {f0:.6f}, {f1:.6f}, {f2:.6f} Hz")
print("analytical tensile-stiffening checks: PASS")
```

Executed January 1, 2027 with local Python 3.12.16. The numbers below are classical ideal-beam results rather than Mechanical solver output.

```text
plane mode 1: 22.961325, 26.219818, 29.115894 Hz
plane mode 2: 91.845301, 95.271113, 98.577942 Hz
plane mode 3: 206.651927, 210.112652, 213.517293 Hz
analytical tensile-stiffening checks: PASS
```

## Create and transfer controlled pre-load states

Use an authorized test installation with the exact 2025 R2 software and compatible solver files. Create a single uniform line-body beam, material properties and section as above, with a sufficiently refined uniform beam mesh. Confirm that the chosen line-body/section orientation gives the physical depth direction and actual mass. Set the supports such that transverse displacement is restrained at both ends while bending rotations are free and axial displacement is restrained only at the left end. Eliminate rigid torsion without fixing bending rotations; review the resulting DOF constraints to ensure that they do not impose unintended clamp stiffness. If the supports available in the model do not represent the reference accurately, report that limitation and compare a separately computed reference for the actual support conditions.

Construct a Static Structural analysis applying axial tensile force at the free end with two equilibrated load steps at 1000 and 2000 N. Preserve available restart points at both final load-step states using the installed analysis data-management guidance; merely saving contour results does not prove the restart file set exists. Retain the whole upstream solution and confirm its converged reactions, nonzero tension, small displacement and actual end points. Include large-deflection effects where appropriate to capture the intended stress-stiffening response. Choice of solver and geometric-nonlinearity settings should be reviewed against the intended model and retained consistently.

Create an independent stress-free Modal model with equivalent material, mesh and supports. Then create linked Modal systems from the solved static structural solution (one for each target state), sharing the intended model and drawing pre-stress files from that upstream solution. In each linked Modal system inspect the Pre-Stress object. Set Pre-Stress Define By to the desired load-step/time option; verify Reported Loadstep, Reported Substep and Reported Time correspond to the intended equilibrated state. Retain those values next to the upstream reaction/axial stress, rather than recording the requested state alone. Do not add a new support set to a linked pre-stressed Modal analysis; its supports come from the upstream static analysis, per the documentation. Inspect Load Control and (if applicable in more complex models) Contact Status; do not force a different contact state or follow a different load path for the sake of solver time. The beam is a simple conservative tension case, not a validation of follower pressure or rotor gyroscopic effects.

Request enough modes to cover the first three target-plane bending modes regardless of their position among modes in the other plane or axial/torsional families. Export frequencies alongside mode-shape samples at consistent coordinates, identify planar shapes with their nodal patterns, and compare with the reference sin(n*pi*x/L). Normalize shape direction and amplitude consistently; sign reversals are harmless. Use matched mode identities and frequency shifts, not global index pairing or the displayed deformation magnitude as physical vibration amplitude. If modes cross or form a cluster in a more complex fixture, qualify the subspace and mode expansion, not just scalar frequencies.

Predeclare a mesh convergence gate (for this small fixture, e.g. relative frequency change <0.5% on halving element length) independently of a reference-frequency tolerance (e.g. 2% of the ideal prediction after accounting for beam theory/support differences). These are proposed experimental thresholds, not vendor or code requirements. Verify the same reaction states and properly matched mode families, with the expected positive tensile stiffness trend. If results disagree, diagnose section orientation, base-state selection, support definition, missing restart artifacts and solver options; do not loosen gates blindly.

## Separate the two HPC workloads

Benchmark the base Static Structural solve and each perturbation/modal extraction as distinct work units. Record the upstream run identifier, input hashes and restart dataset manifest, data staging read time, separate solver phases, peak memory, scratch occupancy, process layout and physical CPU allocation. For each modal trial keep the base-state files immutable and use a fresh result directory. Do not time accidental recomputation of upstream steps as modal extraction; conversely include upstream file creation and transfer if evaluating whole-workflow cost. Check final solver messages against the selected modal solver and record if defaults changed across resources. Re-run the frequency and mode-identity gates after changes to solver methods, core allocation or scratch placement.

For repeated parameter studies, compare end-to-end resource costs and whether a validated base state may be reused without changing the underlying physical conditions. A faster eigensolve that reads a wrong state yields zero accepted work. Restore the retained base definition and linked restart selection on failure. For same-state eigensolver comparisons, see [Mechanical PCG Lanczos versus Block Lanczos](/writing/ansys-mechanical-modal-lanczos-solver-validation/) and [Mechanical sparse solver memory sizing](/writing/ansys-mechanical-sparse-solver-memory/).

Primary sources reviewed January 1, 2027: [Mechanical 2025 R2 Modal Analysis](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/wb_sim/ds_modal_analysis_type.html), [Mechanical 2025 R2 Pre-Stress object](https://ansyshelp.ansys.com/public/views/secured/corp/v252/en/mech_obj/ds_pre_stress_o_r.html), and [Workbench Pre-Stress Modal template](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/wb2_help/wb2h_prestressmodal.html).
