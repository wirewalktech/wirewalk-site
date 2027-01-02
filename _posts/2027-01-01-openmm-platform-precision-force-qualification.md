---
layout: post
title: "OpenMM platform precision: qualify force accuracy before GPU throughput"
seo_title: "OpenMM CUDA Precision and Force Accuracy Acceptance Test"
description: "Qualify OpenMM CPU and CUDA precision modes using matched coordinates, an analytic harmonic-force fixture, representative snapshots and integration stability."
summary: "Separate instantaneous force correctness, trajectory validity and GPU throughput before admitting a molecular dynamics configuration."
date: "2027-01-01T11:27:00-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/openmm-platform-precision-force-qualification/
tags: [OpenMM, Molecular Dynamics, GPU, CUDA, Precision, Scientific Computing]
content_type: How-to
domain: HPC application performance
application: OpenMM
app_family: open-scientific-applications
---

OpenMM can execute molecular dynamics on different compute platforms and allows users to select precision properties for supported GPU backends. A faster molecular simulation is not automatically a scientifically acceptable substitution: force errors, integration error, and changes in long-run statistical observables require different checks. Qualify precision together with the molecular system and integrator, not solely with the GPU generation.

The documented baseline here is OpenMM 8.2.0's [platform-specific properties](https://docs.openmm.org/8.2.0/userguide/library/04_platform_specifics.html), [Context API](https://docs.openmm.org/8.2.0/api-python/generated/openmm.openmm.Context.html), [HarmonicBondForce API](https://docs.openmm.org/8.2.0/api-python/generated/openmm.openmm.HarmonicBondForce.html), and [standard force equations](https://docs.openmm.org/8.2.0/userguide/theory/02_standard_forces.html), checked January 1, 2027. This is a documented version-specific qualification procedure, not a statement about the newest release or every GPU/software combination. OpenMM 8.2 documents CUDA precision choices of single, mixed and double; the mixed option changes integration precision relative to force arithmetic. Confirm your actual installed package, driver, plugin and device support before running. OpenMM and its GPU kernels were unavailable in this local test environment. Only the separately shown analytic arithmetic was executed locally; no physical trajectory or benchmark has been measured.

## Establish an independent force baseline

Force correctness is easiest to isolate before taking any integration steps. OpenMM's harmonic potential has energy one-half times k times the square of the distance from equilibrium. For a single bond between two particles along the x axis, the force on particle zero pulls it toward particle one when the bond is stretched; the second feels the opposite force. Some force-field conventions omit the one-half factor, requiring explicit parameter conversion, so preserve the documented convention and units.

Take an equilibrium distance of 0.1 nm, a force constant of 100 kJ/mol/nm squared and a separation of 0.125 nm. In this two-particle nonperiodic fixture, total bond energy is 0.03125 kJ/mol; the force on particle zero is +2.5 kJ/mol/nm along x and particle one experiences -2.5. There are no other force terms. Validate the independent reference first:

```python
import math
k=100.0
r0=0.1
r=0.125
energy=.5*k*(r-r0)**2
force=k*(r-r0)
assert math.isclose(energy,.03125,abs_tol=1e-12)
assert math.isclose(force,2.5,abs_tol=1e-12)
assert math.isclose(force-force,0)
print(f"analytic energy={energy:.5f} kJ/mol")
print(f"analytic x forces={force:.1f}, {-force:.1f} kJ/mol/nm")
print("two-particle reference: PASS")
```

Executed in local Python 3.12.16 on January 1, 2027:

```text
analytic energy=0.03125 kJ/mol
analytic x forces=2.5, -2.5 kJ/mol/nm
two-particle reference: PASS
```

## Run the platform-specific measurement on reserved test resources

The following script is designed for OpenMM 8.2.0, using the documented constructor to pass properties explicitly. It does not use a production system, require external datasets or step an integrator. Save as `bond_probe.py`. Run only in an isolated allocation where the selected platform and device are available; the CUDA device index refers to the runtime's visible device order, not necessarily an administrative physical index. Reject an unavailable or unsupported platform rather than silently switching to another one.

The OpenMM script below is unexecuted here and must be verified on the specified environment:

```text
import argparse
import numpy as np
import openmm as mm
from openmm import unit

p = argparse.ArgumentParser()
p.add_argument("--platform", choices=["Reference","CPU","CUDA"], required=True)
p.add_argument("--precision", choices=["single","mixed","double"], default="mixed")
p.add_argument("--threads", type=int, default=1)
p.add_argument("--device", default="0")
args = p.parse_args()
platform = mm.Platform.getPlatformByName(args.platform)
props = {}
if args.platform == "CUDA":
    props = {"Precision": args.precision, "DeviceIndex": args.device}
elif args.platform == "CPU":
    if args.threads < 1:
        p.error("threads must be positive")
    props = {"Threads": str(args.threads)}

system = mm.System()
for _ in range(2):
    system.addParticle(12.0 * unit.dalton)
bond = mm.HarmonicBondForce()
bond.addBond(0, 1, 0.1 * unit.nanometer,
             100.0 * unit.kilojoule_per_mole / unit.nanometer**2)
system.addForce(bond)
integrator = mm.VerletIntegrator(0.001 * unit.picoseconds)
ctx = mm.Context(system, integrator, platform, props)
ctx.setPositions([mm.Vec3(0,0,0), mm.Vec3(0.125,0,0)] * unit.nanometer)
state = ctx.getState(energy=True, forces=True)
e = state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole)
f = state.getForces(asNumpy=True).value_in_unit(
    unit.kilojoule_per_mole / unit.nanometer)
print("OpenMM", mm.version.version, ctx.getPlatform().getName())
print({key: platform.getPropertyValue(ctx, key) for key in props})
print("energy", e, "forces", f.tolist())
np.testing.assert_allclose(e, 0.03125, rtol=1e-5, atol=1e-7)
np.testing.assert_allclose(f, [[2.5,0,0],[-2.5,0,0]], rtol=1e-5, atol=1e-6)
print("harmonic force fixture: PASS")
```

Suggested commands, also unexecuted:

```sh
python bond_probe.py --platform Reference
python bond_probe.py --platform CPU --threads 1
python bond_probe.py --platform CUDA --device 0 --precision single
python bond_probe.py --platform CUDA --device 0 --precision mixed
python bond_probe.py --platform CUDA --device 0 --precision double
```

The assertions use proposed tolerances suitable for this deliberately trivial configuration, not tolerances for proteins, force matching or GPU architecture equivalence. A small force fixture passing merely rejects some configuration, sign and unit mistakes; it cannot establish long-range PME behavior or the integration stability of an actual biochemical system.

## Compare representative forces, trajectories and throughput

Prepare an authorized molecular system with immutable input hashes and representative snapshots: initial relaxed state, typical equilibrated state and a challenging but valid configuration. Keep the force-field parameters, cutoffs, neighbor and PME settings, periodic cell, constraints, integrator and time step fixed. For each supported platform and precision setting:

- Evaluate potential energies and per-particle forces at identical stored coordinates before taking a step. Record RMS and maximum vector force difference versus a predeclared reference, and inspect separately near-zero reference forces using absolute error to avoid division by nearly zero.
- Verify energy and force units and any enabled force group selections. Compare the same physical contributions; do not change dispersion or reciprocal-space treatment as a hidden performance knob.
- For a representative constant-energy, unconstrained or consistently constrained test appropriate to the system, evaluate energy drift over the same physical interval under equal numerical controls. If using a thermostat or barostat, conserved-energy drift is not automatically the correct diagnostic; choose ensemble observables and run controlled replicated tests instead.
- For the science workload, compare preselected distributional observables with uncertainty estimates across independent initial conditions. Divergent trajectories do not automatically indicate an incorrect statistical ensemble; deterministic replay is a separate acceptance requirement that is version-, method- and platform-specific.
- Only for configurations passing these gates, measure simulated physical time per wall-clock day, startup and equilibration separately from steady integration, GPU memory, CPU resources, and checkpoint/output overhead. Keep reporting and state retrieval frequency consistent. If a driver or plugin changes, rerun force and trajectory tests before accepting previous timing data.

One GPU per independent simulation may deliver better aggregate ensemble work than assigning multiple devices to one simulation; that is an empirical comparison, not a universal OpenMM rule. The documented CUDA platform supports selecting multiple visible devices via a comma-separated property; topology and system size can influence scaling. Qualify a single simulation versus separate independent simulations with the same total resource budget and report both per-trajectory speed and aggregate accepted trajectory output. CPU threads should fit allocated cores; do not let the process monopolize a shared node by relying on the unconstrained default.

## Admission, rollback and evidence

Accept a precision choice for a specified scientific system only if the agreed force, integration and statistical checks pass and resource or time savings are measured under identical conditions. Retain the previously qualified platform and precision setting, exact software and device manifest, and independent initial state for rollback. If precision or device selection fails, restore that accepted configuration; avoid drawing conclusions from a changed stochastic trajectory alone. No published performance number can replace actual measurement on the candidate system within those criteria.

Related: [NAMD resident GPU topology qualification](/writing/namd3-resident-peer-topology-molecular-dynamics/), [GROMACS GPU-resident update benchmark](/writing/gromacs-gpu-resident-update-ensemble-sizing/), and [scientific simulation application guides](/applications/open-scientific-applications/).

Related engineering method: [OpenMM force groups: qualify energy decomposition and integration coverage](/writing/openmm-force-group-integration-coverage-qualification/).
