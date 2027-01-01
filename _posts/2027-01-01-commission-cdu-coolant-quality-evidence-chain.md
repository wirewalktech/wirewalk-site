---
layout: post
title: "Accept CDU coolant quality with a traceable evidence chain"
seo_title: "Liquid-cooled data center CDU coolant quality acceptance and sampling"
description: "Build a coolant commissioning record that connects approved wetted materials, fluid lots, fill history, representative samples and laboratory decisions."
summary: "A procurement and operations guide for releasing liquid-cooled rack technology loops based on current, attributable chemical and cleanliness evidence."
date: "2027-01-01T17:40:10-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/commission-cdu-coolant-quality-evidence-chain/
tags: [HPC, CDU, Liquid cooling, Coolant, Procurement, Reliability]
content_type: Technical guide
domain: Data center infrastructure
reference_topics: [facilities, architecture-procurement, benchmarking, reliability]
---

A cooling distribution unit (CDU) can deliver the requested flow and heat rejection while the fluid chemistry, cleanliness or materials-compatibility evidence remains unresolved. That is not a reason to accept the loop provisionally and lose track of its charge history. A fluid-quality commissioning decision is attached to a particular technology cooling system, composition and revision of the approved installation; it is not attached to a vendor's product name alone.

This guide addresses procurement and handover evidence for single-phase, cold-plate-cooled HPC and AI racks. Its focus is the records decision, not a chemical treatment procedure. The Python record fixture was executed locally on synthetic identifiers and decisions. No fluid, rack or facility was tested.

## 1. Know which loop and specification are being accepted

The [OCP Guidelines for Using Propylene Glycol Based Heat Transfer Fluids in Single Phase Cold Plate Based Liquid Cooled Racks, v1.0.0](https://www.opencompute.org/documents/guidelines-for-using-propylene-glycol-based-heat-transfer-fluids-in-single-phase-cold-plate-based-liquid-cooled-racks-final-pdf/) address glycol-based heat transfer fluids, materials, operation, commissioning and monitoring. Their sections 5 and 6 discuss fluid installation, quality documentation, cleanliness, sample retention and monitoring. The guidance recognizes water-based alternatives and calls for project-specific engineering assessment. Do not apply its chemistry ranges to a different working fluid.

The [OCP liquid-cooling integration and logistics white paper, revision 1.0.1](https://www.opencompute.org/documents/ocp-liquid-cooling-integration-and-logistics-white-paper-revision-1-0-1-pdf/#page=13) discusses handling and integration of liquid-cooled components. The manufacturer of the integrated system should supply its actual approved fluid, contact-material list, procedures, test methods and chemistry acceptance ranges, mapped to each relevant component and warranty condition.

On the drawing, give separate identities to the building-side water system, CDU heat exchanger boundary and each isolated technology-side loop. Identify any parts transporting a separate factory charge, documentation of commissioning fluids used before delivery, and downstream branches. A laboratory report from a facility loop is not evidence of the installed technology-loop fluid. Do not merge distinct loop histories merely because two CDUs share the same product.

## 2. Convert declarations into a controlled handover record

At procurement, make the following deliverables part of the agreed interface. An asset database entry, an unsigned email or an instrument screenshot is not the whole evidence package.

| Record group | Required evidence | Signoff question |
|---|---|---|
| Approved composition | Fluid identity, technical and safety data, concentration basis, supplier and equipment revision | Is the proposed formulation explicitly approved for the assembled system? |
| Wetted components | Part and revision list for manifolds, plates, seals, hoses, couplers and heat exchanger surfaces | Have material combinations been reviewed by the relevant design authority? |
| Delivery lot | Lot identifier, source, acceptance documentation or certificate of analysis where agreed | Does the batch evidence correspond to what arrived? |
| Installation | Authorized cleaning/handling records, completion of approved leak and cleanliness checks, fill and top-up records | Are process and final charge traceable? |
| Independent observation | Sample identifier, loop and location, chain of custody, collection method, time, lab report and methods | Does the tested specimen represent the installed fluid? |
| Disposition | Comparison to approved sample-specific limits, deviations, engineering owner and follow-up | Is acceptance or hold justified? |

OCP v1.0.0 section 5.2 addresses certificates of analysis and materials conformance, and section 6 identifies monitoring matters including acidity/alkalinity, concentration and visible condition. The exact values, methods, laboratory capabilities and action thresholds must come from the approved project requirements. A concentration expressed as a volume percentage cannot be compared directly with a mass percentage without formulation-specific conversion. A generic refractometer reading should not be assumed to be the glycol concentration of every inhibited fluid.

## 3. Establish a sample generation boundary

Give each approved charge state a revision or generation ID. Define with the supplier which maintenance events invalidate which evidence. A fluid replacement or an unverified top-up may change composition; a previously valid specimen is no longer sufficient evidence of the new state if the agreed plan requires requalification. An old laboratory report may still help identify a trend, but cannot silently pass a current acceptance gate.

An original logical evidence flow is:

```text
Approved component and fluid matrix
                 |
Delivery lots -> fill record -> loop charge revision
                                          |
                        attributable representative sample
                                          |
                       laboratory result + approved limits
                                          |
                     signed disposition -> controlled release
```

Maintain separate records for baseline samples retained under approved storage arrangements, subsequent operational samples and the original delivered lot. The approved sampling protocol defines location, method, timing, handling, storage, analytical method and permitted sample age. Use qualified personnel, approved lab processes and applicable chemical safety requirements. Do not open connectors, draw samples, add materials, circulate cleaning chemistry or change filtration in order to reproduce this guide.

A hydraulic pressure reading is useful corroboration, not a chemistry result. For instance, a rising filter differential at the same characterized flow and fluid temperature may warrant investigation. A comparison at changed flow, different viscosity or altered pump control is not the same test. Request the manufacturer's differential-pressure guidance and permitted filter condition envelope; use the [CDU branch cooling capacity guide](/writing/qualify-cdu-branch-cooling-capacity/) for the separate hydraulic evidence.

## 4. Exercise the handover logic without real liquid

The following small Python 3 fixture is a reproducible record validator for a hypothetical procurement process. The lab decision is an input to the program, not calculated from a concentration. All identifiers and “within approved specification” declarations are synthetic. In production, authenticated evidence, exact approved spec revision, actual timestamp recency, signatures and a disposition for each deviation must be required in addition to these simplified fields. Enforce exact boolean declarations for approval and certificate presence, rather than accepting truthy strings or other types.

```python
required = "loop lot method lab_report sample_id".split()

def gate(row):
    reasons = [f"missing:{k}" for k in required if not row.get(k)]
    if row.get("sample_loop") != row.get("loop"):
        reasons.append("wrong-loop")
    if row.get("sample_epoch") != row.get("fill_epoch"):
        reasons.append("superseded-sample")
    if not row.get("compatibility"):
        reasons.append("compatibility-not-approved")
    if not row.get("coa"):
        reasons.append("missing-coa")
    if row.get("lab_outcome") != "within approved specification":
        reasons.append("quality-review-not-cleared")
    return "; ".join(reasons) if reasons else "READY FOR SIGNOFF"

base = dict(loop="TCS4", lot="LOT-A", method="METHOD-V1",
            lab_report="LAB-001", sample_id="S1", sample_loop="TCS4",
            sample_epoch=2, fill_epoch=2, compatibility=True,
            coa=True, lab_outcome="within approved specification")

for name,overrides in [
    ("fresh",{}), ("other-loop",dict(sample_loop="TCS5")),
    ("after-topup",dict(fill_epoch=3)),
    ("missing-evidence",dict(coa=False,compatibility=False,
                             lab_report="",lab_outcome="pending"))
]:
    print(name,gate({**base,**overrides}))

assert gate(base) == "READY FOR SIGNOFF"
assert "superseded" in gate({**base,"fill_epoch":3})
```

Local synthetic execution:

```text
fresh READY FOR SIGNOFF
other-loop wrong-loop
after-topup superseded-sample
missing-evidence missing:lab_report; compatibility-not-approved; missing-coa; quality-review-not-cleared
```

A properly scoped report advances to signoff rather than automatically releasing equipment. The wrong-loop and superseded rows fail even though their lab outcome fields say the fluid conforms. This is intentional: correctness of an individual result does not prove it applies to the charge being accepted. The last row preserves several actionable reasons instead of allowing the first failed check to hide other missing evidence.

## 5. Release, hold and recover under an approved procedure

Before the integrated cooling system is commissioned, have the accountable engineer and relevant supplier assess any unresolved material, sample or chemistry question. If a test falls outside approved values, quarantine the disposition for review and follow the documented supplier-approved recovery procedure. Do not independently correct pH, blend formulations, substitute inhibitors or choose a new concentration based on a generic table. Record any authorized intervention, assess which evidence became invalid and repeat the required checks before release. A repair of the data record is not a physical rollback.

The handover should list which monitoring observations will be collected, approved procedures and interval, limit owner, lab contact path, revision control and actions for stale or out-of-range observations. OCP section 6 describes routine and annual analysis considerations; project-specific fluid and component documentation governs the actual intervals. Record metrology and chain-of-custody exceptions as evidence limitations, not as a pass.

Carry fluid evidence alongside [liquid-cooled rack boundary observations](/writing/observe-liquid-cooled-gpu-rack-boundaries/) and [rack dew point margin commissioning](/writing/commission-liquid-cooled-rack-dew-point-margin/). One demonstrates traceable fluid quality, another thermal/hydraulic behavior, and the third local condensation margins. A defensible acceptance package needs all applicable dimensions.
