---
layout: post
title: "Commissioning condensation margin on liquid-cooled GPU racks"
seo_title: "GPU rack liquid cooling dew point and condensation acceptance test"
description: "Use local air measurements, exposed-surface temperatures and uncertainty bounds to commission condensation margins on liquid-cooled HPC and AI racks."
summary: "A conservative, reproducible commissioning method for testing dew point margin at the coldest exposed surfaces, including sensor failure and missing-data gates."
date: "2027-01-01T17:40:10-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/commission-liquid-cooled-rack-dew-point-margin/
tags: [HPC, GPU racks, Liquid cooling, Commissioning, Condensation]
content_type: Technical guide
domain: Data center infrastructure
reference_topics: [facilities, architecture-procurement, benchmarking, observability, reliability]
---

A cold-plate cooling loop need not leak to put moisture near electronics. An exposed surface that becomes sufficiently cold relative to the surrounding air can condense water from that air. A rack can meet its power and steady heat-removal acceptance requirement but still fail a condensation-margin test during a humidity excursion, load transition or local air mixing event. Commission the margin explicitly; do not accept a dashboard showing only facility water supply temperature.

The method below applies to single-phase, liquid-cooled HPC and AI installations where condensation must be avoided around sensitive equipment. It is a proposed test and decision rule, not an approved temperature policy for any specific product. The small Python test was executed locally with synthetic data only; no instrument, CDU, rack or cluster was accessed.

## 1. Measure the correct pair, not the convenient pair

The dew point relevant to a cold fitting or manifold is the dew point of air reaching that surface. Room-average relative humidity is not that measurement. Relative humidity also varies with temperature: a change in relative humidity alone need not indicate a corresponding change in water vapor content. The [US National Weather Service explanation](https://www.weather.gov/arx/why_dewpoint_vs_humidity?force_isolation=true) distinguishes saturation conditions from relative humidity.

The [OCP Advanced Cooling Facilities Reference Design Guidance, revision 1](https://www.opencompute.org/documents/ocp-acf-reference-design-guidance-white-paper-r1-pdf/#page=11) describes dew point as a relevant facility design consideration alongside the environmental class. The [OCP Advanced Cooling Solutions cold-plate requirements](https://www.opencompute.org/documents/ocp-acs-liquid-cooling-cold-plate-requirements-pdf#page=10) discuss cold-plate technologies and coolant choices. Neither is a replacement for the integrated equipment's environmental limits or the design authority's humidity strategy.

For acceptance, make a drawing like this, adapting it to the actual system:

| Measurement location | Air measurement | Surface or fluid measurement | Why |
|---|---|---|---|
| Facility envelope and supply ingress | Local dry bulb and relative humidity | Facility supply temperature | Distinguish building boundary from IT loop |
| CDU technology-loop outlet | Air near the enclosure | Outlet and approved exposed cold surfaces | Identify supply-side risk |
| Rack distribution inlet | Air where manifolds and couplers sit | Coldest relevant approved fitting surface | Check local rack boundary |
| Equipment entry and internal interfaces accessible to approved instrumentation | Local air or qualified equivalent | Documented exposed cold point | Establish equipment-specific protection |
| Mixed-air or other unusual transition | Local air | Surface temperature | Capture humidity gradients and local excursions |

The table is a Wirewalk design checklist, not a generic requirement to attach sensors to any piece of equipment. An insulating cover, metallic mounting method or airflow change can alter the temperature an instrument reports. A liquid temperature is not necessarily the temperature of the exposed outer surface; if it is to be used as a conservative proxy, document how the engineering team established that relation.

## 2. Calculate a lower bound on margin

The [NWS vapor pressure calculator and derivation](https://preview.weather.gov/media/epz/wxcalc/vaporPressure.pdf#page=1) give a Celsius-based approximation for saturation vapor pressure. If the dry-bulb temperature is T in Celsius and R is relative humidity in percent, the vapor pressure is saturation pressure multiplied by R/100. Inverting that relationship gives this calculator:

```text
x = 7.5 × T / (237.3 + T) + log10(R/100)
Td = 237.3 × x / (7.5 − x)
```

This approximation is used here over an ordinary indoor, above-freezing temperature range. Systems with different atmospheric conditions, formula requirements or instrument characteristics should follow their approved metrology procedure.

Nominal margin is exposed-surface temperature minus calculated dew point. A conservative alternative is a lower bound for the difference. If the dry bulb and humidity uncertainty bounds are uT and uR, the surface temperature uncertainty is uS and the additional model allowance is uM, use the high endpoint of dew point and low endpoint of surface temperature:

```text
Td_high = Td(T + uT, min(100, R + uR))
margin_low = (surface − uS) − Td_high − uM
```

The monotonicity of the approximation in this range makes these end points appropriate for a bounded arithmetic check. These allowances are not statistical confidence intervals; they are engineering bounds only if the instrument and model documentation supports them. A site-defined reserve can then be compared against the conservative margin. This avoids presenting a number with two decimal places as two-decimal measurement accuracy.

## 3. Reproduce a small acceptance fixture

Run the following as ordinary user Python 3 code on a workstation. The invented allowances are only for the fixture: do not adopt them as equipment specifications. Age is the age of the oldest required sample in this simplified paired record. Operational use also needs independently checked time skew, finite numeric inputs within the qualified air/surface temperature and humidity ranges, and a valid nonnegative age from a trustworthy timestamp. The small fixture assumes typed, finite temperatures.

```python
from math import log10

def dew(t, rh):
    if not 0 < rh <= 100:
        raise ValueError("humidity outside formula domain")
    x = 7.5*t/(237.3+t) + log10(rh/100)
    return 237.3*x/(7.5-x)

def check(t, rh, surface, age):
    if age > 30 or not 0 < rh <= 100:
        return "HOLD: stale or invalid"
    upper = dew(t+0.3, min(100, rh+3))
    margin = surface-0.4-upper-0.3
    return (f"Td={dew(t,rh):.2f} upper={upper:.2f} "
            f"margin={margin:.2f} "
            + ("PASS" if margin>=2 else "HOLD"))

assert abs(dew(25,100)-25)<1e-10
assert dew(25,65)>dew(25,50)
for name,t,rh,s,age in [
    ("A",25,50,20,5), ("B",25,65,19,5), ("C",25,50,20,45)
]:
    print(name,check(t,rh,s,age))
```

The actual execution of the synthetic fixture returned:

```text
A Td=13.86 upper=15.03 margin=4.27 PASS
B Td=17.96 upper=18.97 margin=-0.67 HOLD
C HOLD: stale or invalid
```

All temperatures and margins are degrees Celsius; age is seconds. B has a nominal margin above zero but cannot demonstrate a positive bounded margin. C has no admissible numerical result. A is not a rack safety certification: it satisfies only the hypothetical two-degree bound in a single valid record.

## 4. Write the commissioning test around transitions

Only qualified personnel may conduct tests at a designated, authorized installation with the integrated supplier's and facility engineer's approved procedure. Do not manipulate cooling setpoints, humidity controls, flow, insulation, alarms or interlocks for this article's calculation. Begin by reviewing documentation and capturing passive telemetry at admitted operating points. Any deliberate excursions require separate approval, hazard analysis, independent protective instrumentation and defined stop conditions.

A useful test matrix includes the normal operating climate envelope, transitions from commissioned idle to allowed compute load and return, and the facility modes contemplated in the design. Seasonal transitions and restart after maintenance deserve evidence if they alter environmental conditions; if an environmental condition cannot safely be reproduced, require documented supplier evidence and mark that portion untested. Include synchronized air, surface, fluid and equipment health readings rather than assuming equilibrium at each moment.

Predeclare sensor locations, uncertainty budgets, sample quality flags, maximum permitted skew and age, reserve and dwell criteria, and the approved response to a stale or missing observation. Confirm that dashboards distinguish insufficient evidence from an adequate margin. Record the minimum admissible margin by location, time spent near the contractual limit, and whether alarm or supervisory responses occurred as designed. A median margin cannot pass a minimum-margin requirement.

## 5. Acceptance and operational handover

Reject an incomplete instrument map, unqualified surface proxy or incompatible environmental envelope before committing to production density. Hold the implicated configuration if any required observation is missing, if a protected surface lacks the requested margin, if equipment reaches its safety limit or if the margin response was not verified. Return to the supplier-approved condition under the commissioning lead's direction; this method offers no independent control adjustment.

Require retained raw synchronized observations, calibration records, local sensor IDs, model version, calculations and exception disposition. During operation, retain a comparable baseline and investigate changes after rack layout shifts, insulation work or facility changes. The goal is a traceable margin, not the coldest attainable coolant.

For steady thermal and hydraulic evidence, use [CDU branch cooling capacity qualification](/writing/qualify-cdu-branch-cooling-capacity/). For selecting observation boundaries across air and liquid systems, see [liquid-cooled GPU rack telemetry](/writing/observe-liquid-cooled-gpu-rack-boundaries/). Condensation evidence is a separate acceptance dimension, not a substitute for either.
