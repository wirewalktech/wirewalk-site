---
layout: post
title: "Qualify CDU cooling capacity branch by branch before accepting a GPU rack"
seo_title: "GPU rack CDU liquid cooling capacity and branch acceptance test"
description: "Evaluate CDU heat balance, branch flow, pressure-drop curves and conservative thermal capacity before accepting a liquid-cooled HPC or AI rack."
summary: "A commissioning method for rejecting liquid-cooled racks whose total capacity conceals underperforming cold-plate branches."
date: "2027-01-01T15:28:37-05:00"
category: HPC Architecture
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/qualify-cdu-branch-cooling-capacity/
tags: [HPC, Liquid cooling, CDU, GPU racks, Procurement]
content_type: Technical guide
domain: Data center infrastructure
---

A cooling distribution unit (CDU) can transfer enough heat in aggregate while a rack branch cannot support its assigned equipment. A single reported rack kilowatt figure is not an acceptance criterion. Verify the distribution and its operating envelope before committing to accelerator density. This is a proposed commissioning method, informed by the Open Compute Project's cold-plate requirements; the numerical fixture below is synthetic, not a measurement of an installed CDU.

## 1. Agree on the boundary and operating conditions

The [OCP Advanced Cooling Solutions liquid cooling cold plate requirements](https://www.opencompute.org/documents/ocp-acs-liquid-cooling-cold-plate-requirements-pdf#page=16) identify flow, inlet/outlet temperature, pressure and pressure drop among parameters that characterize cold-plate operation. Its CDU and manifold discussion in sections 5.3 and 5.4 distinguishes facility water from the technology cooling loop and the distribution of liquid to equipment. Use the exact integrated equipment manufacturer's current approved performance curves, fluid specification, temperature range and operating limits for contractual acceptance; the OCP document is not an individual SKU qualification.

Request a signed topology drawing showing the facility-water interface, heat exchanger, technology cooling loop, manifolds, parallel branch IDs, sensors, cold-plate assemblies and bypasses. Identify which devices remain air-cooled and their separate heat rejection requirements. Ask suppliers for heat load by branch and operating state; permissible equipment inlet temperature; pressure-drop versus flow curves at the actual coolant concentration and temperature; available differential pressure after rack manifolds and connections; and instrumentation calibration tolerances.

Two drawings with different boundaries cannot support one heat-balance equation. Fluid entering the first of several series cold plates is not an independent second branch. Do not double-count transfer on the primary and secondary sides of the same heat exchanger.

## 2. Specify a safe and reviewable test

Only qualified facility and equipment commissioning personnel may perform physical commissioning on an authorized test installation. Follow the manufacturer's approved fill, purge, leak detection, isolation, electrical safety and emergency procedures. Retain all protective interlocks. This guide does not authorize changing valve positions, pump speeds, temperature limits or running a facility at its limits.

Record sensor calibration, loop fluid specification and property data, inlet/outlet measurement locations, and sample time alignment. Establish a stable unloaded baseline, then perform the engineering team's approved load steps with defined dwell durations and stable-temperature criteria. At each completed step collect both rack and branch flows, fluid temperatures, differential pressure, CDU state, residual air cooling and equipment health telemetry. Freeze the temperature and flow acceptance envelope in advance. If a protective alarm, leak indication, unacceptable equipment health or inadequate facility capacity is observed, stop and follow the approved procedure; avoid overriding throttling or alarms to continue a test.

Do not average transient readings and present the average as steady-state heat balance. Time-shifted measurements, changing thermal mass, bypass flow and short dwell periods can all conceal a branch's deficiency.

## 3. Compare heat balance with the hydraulic operating point

At steady state the sensible heat carried by a single compatible-fluid branch can be estimated as:

`P_kW = mass_flow_kg_s * cp_kJ_kg_K * (Tout_C - Tin_C)`

If flow is measured volumetrically, use the documented density at the actual fluid composition and temperature; never substitute a water constant for an unknown mixture. Subtracting documented adverse tolerances from each positive input gives a conservative bound for a simple bounded-error model. Where correlated errors, varying properties or significant transient storage matter, require a more suitable uncertainty model from the instrumentation team.

A branch must also meet the supported equipment flow at the available pressure differential. Plot each supplier's pressure-drop curve and compare its operating point with the CDU and manifold envelope for that operating configuration. A pump catalogue maximum flow and maximum head are not simultaneous values. Confirm flow remains acceptable under expected neighboring branch loads, excluding any configuration not approved by the supplier.

Here is a small executable **arithmetic fixture**, using hypothetical mass flows and temperatures, not design recommendations:

```python
from math import isfinite
def heat_kw(q, cp, delta_t, dq, dcp, dt):
    values = q, cp, delta_t, dq, dcp, dt
    if not all(isfinite(v) and v >= 0 for v in values):
        raise ValueError("invalid inputs")
    return max(0,q-dq)*max(0,cp-dcp)*max(0,delta_t-dt)

a = heat_kw(1.20,3.9,8.5,.05,.1,.2)
b = heat_kw(.90,3.9,7.5,.05,.1,.2)
assert round(a,2)==36.27 and round(b,2)==23.58
assert a+b >= 58 and b < 25
print(f"Conservative total: {a+b:.2f} kW; B: {b:.2f} kW")
```

Wirewalk executed the arithmetic locally with Python 3.12.16 on January 1, 2027. The conservative branch values were 36.27 and 23.58 kW, totaling 59.85 kW. The hypothetical combined 58 kW requirement is met, but the hypothetical 25 kW branch B requirement is not. No rack equipment was operated.

## 4. Procurement gates and recovery

| Gate | Evidence required |
| --- | --- |
| Configuration | Signed installed topology and supported fluid, temperature and hardware combination |
| Heat transport | Each independent branch meets its assigned heat capacity under the agreed uncertainty policy |
| Hydraulics | Measured branch flow and pressure fall inside the manufacturer's approved operating envelope |
| System | Facility and technology loop balance within an agreed tolerance; separate air cooling accepted |
| Resilience | Only approved commissioning demonstrations of alarm handling and intended redundancy; no improvised fault injection |
| Handoff | Calibrated sensor list, raw time-series evidence, acceptance status and unresolved exceptions |

A failed gate is a hold on the affected rack's capacity commitment, even if aggregate cooling is sufficient. Return the installation to its approved baseline using the commissioning procedure and obtain a corrective plan. Requalify the actual corrected configuration, including the affected neighboring branches. Nothing in this procedure establishes a universal CDU sizing factor.

For the complementary telemetry boundary, see [Observe both cooling boundaries in a hybrid-cooled GPU rack](/writing/observe-liquid-cooled-gpu-rack-boundaries/) and the [engineering field library](/guides/engineering-field-library/).

**Related acceptance guide:** [Fluid-quality evidence and traceable charge revisions](/writing/commission-cdu-coolant-quality-evidence-chain/).
