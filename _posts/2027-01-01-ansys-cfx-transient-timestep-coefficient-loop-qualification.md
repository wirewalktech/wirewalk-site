---
layout: post
title: "Ansys CFX transient simulation: separate timestep accuracy from coefficient-loop convergence"
seo_title: "Ansys CFX Transient Timestep and Coefficient Loop Validation"
description: "Qualify CFX 2026 R1 transient timestep and inner iteration settings using periodic flow conservation, harmonic phase, accepted physical-time throughput and repeatability."
summary: "Perform a two-axis convergence sweep before purchasing CPU hours for transient CFD; evaluate the simulated interval rather than iteration count."
date: "2027-01-01T15:28:37-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/ansys-cfx-transient-timestep-coefficient-loop-qualification/
tags: [Ansys CFX, CFD, Transient, Convergence, Timestep, HPC]
content_type: How-to
domain: HPC application performance
application: Ansys CFX
app_family: commercial-simulation
---

A CFX transient simulation advances through physical time, with inner coefficient iterations used at each timestep. Reducing the number of timesteps may deliver good benchmark time while suppressing the physics of interest; increasing inner iterations cannot remove temporal discretization error. Likewise a small timestep with poorly converged equations can produce unreliable transients. Harnessing more MPI ranks is only sensible once these two numerical axes are isolated.

This procedure uses CFX 2026 R1, not a claim about later releases. The [CFX reference guide, transient variables](https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/pdf/Ansys_CFX_Reference_Guide.pdf#page=533) distinguishes the outer timestep count from the iteration count inside each timestep. The [modeling guide, global balances](https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/cfx_mod/i1323938.html) explains conservation diagnostics and specifically cautions about transient accumulation terms when convergence is declared after one coefficient iteration. The [adaptive timestep discussion](https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/pdf/Ansys_CFX-Solver_Modeling_Guide.pdf#page=576) establishes that changing timestep and inner loop targets changes the integration procedure; its recommendation of at least three loops for short-timescale variable-density predictions is scoped to that situation, not a universal requirement. The licensed solver and HPC nodes were unavailable locally; this is a documented unexecuted qualification procedure plus a separately tested arithmetic fixture.

## Establish a simple transient case before the expensive model

Use a straight, rigid, circular duct, incompressible single-phase Newtonian fluid of constant density and dynamic viscosity, no slip on its wall, specified periodic inlet volume flow (or velocity profile with equivalent flux) and fixed static pressure outlet. For a simple laminar test choose diameter 0.02 m, length 0.2 m, density 1000 kg/m3, dynamic viscosity 0.001 Pa s and mean bulk velocity 0.02 m/s with sinusoidal ±0.004 m/s modulation of period 2 s. The maximum diameter-based Reynolds number is 480 and minimum bulk flow remains forward, making this a useful controlled laminar fixture. Keep the inlet profile and mesh resolution consistent across trials. A fully developed analytical pressure-drop law is not automatically the transient solution of this short duct; do not label that law or the diagnostic phase below as a solver reference.

Create the mesh and model in an authorized 2026 R1 environment. Solve the steady mean-flow state with documented settings first; duplicate its result to initialize each transient run separately. Use the installed CFX-Pre documentation to set the inlet time-dependent expression, total time, fixed physical timestep, minimum and maximum inner coefficient loops and residual convergence target in Solver Control. Keep the transient scheme, spatial scheme, solver precision and partition unchanged until the numerical gates pass. Ensure output monitor values are recorded at each accepted physical timestep, not at every inner iteration.

Monitor signed integrated inlet and outlet mass flow, pressure difference across fixed transverse locations, residual RMS and maximum per equation and coefficient-loop count. Retain the solver's conservation summaries and account for imposed source terms. For this fixed-volume constant-density fixture with no mass source, the physical global storage term is zero. Using one flow-sign convention, the sum of outward signed boundary flows should vanish. This simplification must not be applied to compressible flow, moving grids or phase-changing systems.

## Compare harmonics on exact physical times

A pressure-drop trace driven by periodic flow can contain an offset, harmonic amplitude and phase lag. A synthetic trace permits an independently reproducible diagnostic calculation before exporting solver monitors. The following code calculates the complex first Fourier component on uniform, distinct phase samples over one full period. A solver export should supply the final converged timestep value at each time and reject missing or duplicate times; for an output time grid that is not uniform, use a qualified fit/interpolation or time-weighted integration instead. Do not count the repeated final endpoint as another sample.

```python
import cmath, math
T, N = 2.0, 80
times = [T*n/N for n in range(N)]
theta = [2*math.pi*t/T for t in times]
amp, lag, offset = 8.0, math.radians(30), 20.0
p = [offset + amp*math.cos(x-lag) for x in theta]
# Remove mean and recover cosine convention phase.
mean = math.fsum(p)/N
z = 2/N*sum((y-mean)*cmath.exp(-1j*x) for y,x in zip(p,theta))
assert math.isclose(abs(z),amp,rel_tol=1e-12)
assert math.isclose(cmath.phase(z),-lag,abs_tol=1e-12)
# Hypothetical equal-amplitude trace with incorrect phase:
bad = amp*cmath.exp(-1j*math.radians(45))
assert math.isclose(abs(bad), abs(z), rel_tol=1e-12)
err = abs(bad-z)/abs(z)
assert err > 0.25
rho, diam, u0, u1, viscosity = 1000., 0.02, 0.02, 0.004, 0.001
A = math.pi*diam**2/4
qin = [-rho*A*(u0+u1*math.cos(x)) for x in theta]
qout = [-q for q in qin]  # ideal synthetic signed flows
remax = rho*(u0+u1)*diam/viscosity
assert all(abs(a+b)<1e-14 for a,b in zip(qin,qout))
print(f"Re max={remax:.0f}, mean mass inflow={rho*A*u0:.6f} kg/s")
print(f"mean={mean:.6f} Pa, amplitude={abs(z):.6f} Pa, "
      f"phase={math.degrees(cmath.phase(z)):.6f} deg")
print(f"equal-amplitude 15-degree phase shift error={err:.6f}")
print("synthetic harmonic and flow-sign checks: PASS")
```

Executed locally in Python 3.12.16 on January 1, 2027. The 20 Pa offset, 8 Pa amplitude, 30-degree lag and perfect balance are manufactured signals, not measured pipe pressure or solver conservation.

```text
Re max=480, mean mass inflow=0.006283 kg/s
mean=20.000000 Pa, amplitude=8.000000 Pa, phase=-30.000000 deg
equal-amplitude 15-degree phase shift error=0.261052
synthetic harmonic and flow-sign checks: PASS
```

## Conduct a two-dimensional convergence study

Proposed trials: first perform coarse, medium and fine timesteps of T/40, T/80 and T/160, all with a common sufficiently strict inner residual target and maximum loop allowance. At each timestep size, repeat with a tightened residual target and higher loop allowance; observe actual achieved residuals and iteration counts, not just the configured limit. Then compare the baseline and a candidate cheaper loop setting at the same timestep. Because the reference modeling guide notes one-iteration accumulation effects, confirm that conservation and monitors are assessed at comparable converged points. Record the actual inner-loop distribution and how often a timestep terminates at its maximum without reaching target.

Integrate at least until cycle-to-cycle pressure and flow histories stabilize under predeclared tolerances. Use the same final physical period for the comparison. Ensure temporal outputs resolve higher harmonics and pressure extrema if they matter. With comparable phase grids, compute pressure offset, first Fourier complex coefficient, extrema, cycle-to-cycle difference, integrated mass imbalance and maximum instantaneous normalized imbalance. For this synthetic setup, divide imbalance by the mean absolute inflow or another fixed nonzero reference flow (do not divide by a nearly zero instantaneous flux). An engineering acceptance plan might demand less than 1% mass imbalance and less than 1% pressure amplitude and 2-degree phase differences relative to a tighter accepted numerical baseline, but these are proposed study gates, not universally warranted tolerances. Refine spatial discretization independently before treating that baseline as engineering truth.

A retained periodic pressure signal may have physically important higher harmonics; compare its waveform, not only its first Fourier mode. Above-limit accumulated residuals, missing steps, nonperiodic start-up contamination, or convergence discrepancies remain failures even if the first harmonic passes.

## Translate to HPC economics

At accepted timestep and inner controls, repeat on more physical cores and nodes using fixed placement and the existing [CFX partition overlap qualification methodology](/writing/ansys-cfx-partition-overlap-scalability/). Measure wall time per accepted physical second, allocated core-hours per accepted period, peak memory per node and solver-vs-output time. Report the actual timestep count and total inner iterations so readers can distinguish a faster solve from a less expensive numerical workload. Keep spatial mesh, monitor cadence and field I/O unchanged while comparing resources. If a change to CPU count alters convergence history or a solver backend, repeat the accuracy gates and record that fact rather than accepting a moving baseline. Restore the retained approved initial condition and solver controls if a candidate fails. Do not experiment on running production analyses.

Primary sources reviewed January 1, 2027: [CFX 2026 R1 global balances](https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/cfx_mod/i1323938.html), [CFX Reference Guide, timestep variables](https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/pdf/Ansys_CFX_Reference_Guide.pdf#page=533), and [CFX Solver Modeling Guide, timestep adaptation](https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/pdf/Ansys_CFX-Solver_Modeling_Guide.pdf#page=576).
