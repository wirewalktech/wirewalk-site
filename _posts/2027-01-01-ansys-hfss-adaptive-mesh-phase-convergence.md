---
layout: post
title: "Ansys HFSS adaptive mesh: qualify complex S-parameter accuracy before increasing HPC resources"
seo_title: "Ansys HFSS Adaptive Mesh S-Parameter Convergence Test"
description: "Qualify HFSS 2025 R2 adaptive passes with a rectangular-waveguide reference, complex S-parameters, pass termination and peak memory."
summary: "Distinguish a converged electromagnetic solution from a solver that reached its pass limit; check phase and cutoff against independent physics before an HPC scale test."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ansys-hfss-adaptive-mesh-phase-convergence/
tags: [Ansys HFSS, Electromagnetics, Adaptive Mesh, S-Parameters, Convergence, HPC]
content_type: How-to
domain: HPC application performance
application: Ansys HFSS
app_family: commercial-simulation
---

An electromagnetic HPC benchmark must do more than solve a large matrix. Adaptive meshing may stop because a convergence target is achieved or the configured maximum number of passes is exhausted. A large model can finish with an apparently attractive elapsed time because it completed fewer useful refinement steps. Another model can have an apparently identical magnitude-only response while its transmission phase is wrong. Neither should be admitted by a numerical-accuracy-sensitive engineering workflow.

The documented baseline is Ansys Electromagnetics Suite 2025 R2, HFSS driven solutions. The vendor's [HFSS introduction, section 4](https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v252/en/PDFs/An%20Introduction%20to%20HFSS.pdf#page=67) defines maximum Delta S using the greatest absolute complex difference between corresponding matrix entries of consecutive adaptive passes. The [Viewing Convergence Data reference](https://ansyshelp.ansys.com/public/views/secured/electronics/v252/en/subsystems/hfss/Content/ReportsandPostProc/ViewingConvergenceData.htm) describes the convergence state, pass counts, solved elements and deltas. These are two related but independent checks: stable changes between consecutive discrete solutions and absolute agreement with engineering reference physics. The licensed HFSS runtime was unavailable locally. The proposed solver exercise was not executed; only the independent reference and comparison arithmetic below was run.

## Design a physically interpretable reference

A lossless straight rectangular waveguide is a useful fixture because the transmission phase follows a closed-form dispersion relation, not a second commercial solver. Use an air-filled, uniform guide with ideal perfectly conducting sidewalls, internal transverse dimensions 22.86 mm by 10.16 mm, length 50 mm, and identical wave ports at the two ends excited in the fundamental TE10 mode. Keep the port reference planes at those ends; independently record any de-embedding and normalization. Model only the intended two-port single-mode system. Suppress changes to material properties, boundary assignment and port mode count across trials. Use 8, 10 and 12 GHz for reference comparisons: all lie above the fundamental cutoff and below the next TE mode cutoff in this ideal guide.

For the TE10 mode the cutoff is c/(2a), with c the vacuum speed of light and a the broad dimension. The propagation constant is beta = sqrt((2*pi*f/c)^2 - (pi/a)^2). Transmission magnitude is unity and reflection is zero in the ideal port-matched, uniform lossless structure. Under the exp(+j omega t) convention a forward wave has phase exp(-j beta L); establish the actual frequency-domain convention and reference planes before comparing. Do not silently flip the sign on individual points to make a failing trace pass. Unwrap across a sufficiently fine frequency grid if deriving a group delay, especially near cutoff.

An independent dimensionless comparison also demonstrates why equal transmission magnitudes are insufficient. In the following synthetic reference program, shift the phase by +20 degrees without changing its amplitude.

```python
import cmath, math
c = 299_792_458.0
a, b, length = 22.86e-3, 10.16e-3, 0.05
fc10, fc_next = c/(2*a), min(c/a, c/(2*b))
assert fc10 < 8e9 < 12e9 < fc_next
print(f"TE10 cutoff: {fc10/1e9:.6f} GHz")
print(f"next TE cutoff: {fc_next/1e9:.6f} GHz")
for f in (8e9, 10e9, 12e9):
    beta = math.sqrt((2*math.pi*f/c)**2 - (math.pi/a)**2)
    s = cmath.exp(-1j*beta*length)
    shifted = s*cmath.exp(1j*math.radians(20))
    assert math.isclose(abs(s), abs(shifted), abs_tol=1e-15)
    assert math.isclose(abs(s-shifted), 2*math.sin(math.radians(10)))
    print(f"{f/1e9:g} GHz: beta={beta:.4f} rad/m, "
          f"wrapped phase={math.degrees(cmath.phase(s)):.4f} deg")
print(f"20 degree phase-only complex error: {abs(s-shifted):.6f}")
print("analytic reference checks: PASS")
```

Executed locally using Python 3.12.16 on January 1, 2027 (ideal-guide arithmetic, not HFSS output):

```text
TE10 cutoff: 6.557140 GHz
next TE cutoff: 13.114281 GHz
8 GHz: beta=96.0526 rad/m, wrapped phase=84.8295 deg
10 GHz: beta=158.2383 rad/m, wrapped phase=-93.3192 deg
12 GHz: beta=210.6339 rad/m, wrapped phase=116.5783 deg
20 degree phase-only complex error: 0.347296
analytic reference checks: PASS
```

## Run a clean adaptive-mesh qualification

Use an authorized licensed 2025 R2 installation in a disposable project directory, with unused scratch space and reserved test resources. Capture the release/build, port mode impedance convention, geometry and all solver choices with the input archive. Start with a single driven solution setup at 10 GHz. Keep the chosen adaptive frequency fixed during the initial HPC comparison. In the analysis setup, choose an initial Delta S threshold (for this deliberately simple fixture consider 0.01), a pass limit above the expected convergence effort, and a minimum number of converged passes if applicable. These are proposed engineering settings, not vendor guarantees or universal accuracy tolerances.

1. Use a modest approved process/core allocation; record physical cores, memory capacity, affinity, solver option and available license capacity. Do not benchmark on a login node.
2. Solve the adaptive setup. Right-click the setup and inspect Convergence; retain the table of pass count, solved elements and Delta S as well as solver messages. Check the explicit convergence state and whether the pass limit, not the requested threshold, caused termination.
3. Obtain complex S11, S22, S21 and S12 at 10 GHz, using real and imaginary components or magnitude and phase with units and reference planes retained. Solve the 8 and 12 GHz reference points with independent adaptive setups for this fixture; do not assume convergence at 10 GHz proves mesh adequacy at the other points. Record frequencies exactly.
4. Tighten Delta S (for instance from 0.01 to 0.005) and repeat in a separate test project or controlled fresh solution, not an accidental cached solve. Preserve the same geometry, material, port boundary and de-embedding. Check changes in complex transmission, reflection and convergence traces independently.
5. Predeclare a reference gate suitable for this ideal problem (e.g. absolute reflection magnitude at most 0.01; magnitude error of transmission at most 0.01; complex transmission error at most 0.02 after one fixed, documented convention conversion). Those are Wirewalk fixture proposals, not thresholds for all antennas, connectors or RF circuits. Pass all frequencies, all four port entries, reciprocity and passivity within declared tolerances. Investigate disagreement rather than lowering the gate.

A broad design such as a real antenna or connector additionally needs a mesh- and frequency-resolution convergence study around sharply varying resonances or fields. A pass-to-pass global S-matrix criterion alone cannot establish accuracy for a local electric-field hotspot or radiated efficiency; test those observables and reference cuts separately when they are part of the decision.

## Benchmark HPC resource changes only on accepted work

On a representative licensed design, first converge a reference with fixed accuracy. Compare same-node core counts and then, where supported by the installation, a distributed solution at identical target, options and input. Keep frequency sweep concurrency unchanged for these comparisons, since it is a separate resource dimension. Save per-pass elapsed times and mesh element counts, solver-phase time, peak aggregate and per-process memory, scratch high water, total elapsed and license checkout evidence. Mark peak memory definitions (RSS per process can count shared pages multiple times) and file staging separately.

A pass may take longer for a larger refined mesh even if the solver backend is quicker; compare equal accepted accuracy and analyze like-size passes. Report allocated core-hours per accepted solve (allocated physical cores times elapsed hours), not only clock time. Reject a candidate that reaches its pass cap without meeting the reference gate, changes port convention, exceeds reserved memory or changes the approved solver backend silently. Maintain the untouched baseline project and restore the accepted settings if the faster candidate fails. Evaluate parallel frequency execution separately using the [HFSS frequency-sweep and memory sizing guide](/writing/ansys-hfss-discrete-sweep-versus-distributed-memory/).

Primary sources reviewed January 1, 2027: [HFSS 2025 R2 introduction](https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v252/en/PDFs/An%20Introduction%20to%20HFSS.pdf#page=67), [HFSS convergence data](https://ansyshelp.ansys.com/public/views/secured/electronics/v252/en/subsystems/hfss/Content/ReportsandPostProc/ViewingConvergenceData.htm), and [2025 R2 solution frequency settings](https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v252/en/Subsystems/HFSS/Content/HFSS/SettingtheSolutionFrequency.htm).
