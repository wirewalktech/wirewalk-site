---
layout: resource
title: "HPC spare compatibility and service-case audit"
seo_title: "HPC Spare Parts Planning: Test Replacement Coverage by Service Case"
description: "Test one-to-one assignment of available, approved physical spares against simultaneous component demands, with explicit unknown stock and compatibility evidence."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable procurement tool
permalink: /guides/spare-compatibility-audit/
---

A spare-parts cabinet can look well stocked while a particular pair of failed components cannot both be covered. A qualified flexible spare might be the only replacement for one slot; committing it to a different slot first can create an avoidable shortage. Conversely, ten compatible-looking SKU lines do not prove ten admissible service actions: stock can be reserved, damaged, unsupported for that serial generation, or unavailable within the required service window.

This original offline audit checks physical spare assignment in each predeclared **simultaneous** service case. It produces a confirmed matching, an optimistic matching with unresolved evidence, or a checkable shortage certificate. It neither diagnoses hardware nor instructs anyone to replace parts. Download the [Python audit](/assets/lab-tools/spare-compatibility-audit.py), [synthetic fixture](/assets/lab-tools/spare-compatibility-fixture.json), [reproducible tests](/assets/lab-tools/test-spare-compatibility-audit.py) and [MIT license](/assets/lab-tools/LICENSE.txt). All run with the Python 3 standard library, no network, credentials or inventory writes.

## Build the service evidence before counting stock

NVIDIA's [DGX H100/H200 Service Manual (updated September 13, 2026), introduction and customer-replaceable components](https://docs.nvidia.com/dgx/dgxh100-service-manual/introduction.html) distinguishes components intended for customer replacement from other service cases, requires contacting support for returns and says replacements must be those supplied by NVIDIA. The [network interface card replacement section](https://docs.nvidia.com/dgx/dgxh100-service-manual/network-card-replacement.html) separately requires investigating external connectivity, obtaining the correct replacement through support, system shutdown and validation. These are illustrative documentation of the **support boundary**, not proof that a particular part is compatible, authorized for stocking or installed. Consult the current applicable service agreement and qualified vendor personnel. This guide does not give disassembly, power isolation, or hardware-service instructions.

For each expected physical spare, capture approved inventory identity, actual availability at the specified service horizon, condition, location, support entitlement and reservation. For each explicit spare/demand pair, require reviewed vendor approval of the replacement for that system's exact model, revision, slot and firmware, including any prerequisites and supporting case reference. Mark availability or eligibility no only when the approved evidence rules it out; blank/unreviewed evidence remains unknown. Labels in this audit must be synthetic or nonidentifying; keep physical serials, contracts, customer sites and detailed service documentation private.

The horizon is deliberately binary: the unit is available or unavailable by the planning time, or unknown. Availability yes is a declaration, not an observed stock check by the script. A paired upgrade kit, reusable tool, shared technician, coupled configuration choice or replacement that requires two parts is **outside the one-to-one model**. Do not split a kit into fictional interchangeable components or assume a loaner can simultaneously serve two systems.

## Define the independent scenario roster

Each demand is one required replacement action with one physical unit. Each spare ID represents exactly one unit, not a part-number category or a count. Include all demands in at least one scenario; a scenario contains one or more simultaneous actions. Separate scenario rows are alternative worlds tested independently against the same roster, not a guarantee that stock survives a sequence of incidents. If cases can occur together, include their combined demand list as an explicit case. Explicitly freeze the expected roster from the commissioning and failure-domain plan, not merely the observations that were easy to collect.

| Field | Meaning |
| --- | --- |
| expected_spares | Distinct physical-unit placeholders |
| expected_demands | Distinct simultaneous-service action placeholders |
| availability[].spare / state | yes, no, or unknown for the horizon |
| eligibility[].demand / spare / state | yes, no, or unknown for exact reviewed pair |
| scenarios[].id / demands | Distinct named nonempty alternative cases, no duplicate actions |

An absent availability or pair observation remains unknown, not no. Ineligible known pairs must be explicitly recorded as no; do not omit them to make the optimistic graph look stronger. The union of named scenarios must equal the expected demand roster. The implementation rejects duplicate IDs, JSON keys, repeated observations, unknown fields and out-of-roster references. Limits: 128 demands, 128 spares, 64 scenarios, 1 MiB manifest, 1–48 character ASCII identifier syntax. No numerical physical constraints or vendor claims are inferred.

## Why two matchings instead of one count?

A graph crosses demands to possible spare units. Confirmed edges require both availability and eligibility yes. Optimistic edges permit unknown but exclude either explicitly no. Within each graph an assignment is one-to-one: no demand or spare is used twice. The augmenting-path algorithm displaces an earlier assignment when another valid path exists, rather than giving up after the first greedy choice.

```text
known service demands      approved physical units
  flexible  ----------------  unit F
      |                         |
      +---------------------> unit L
  restricted ----------------> unit F

complete matching: flexible -> L, restricted -> F
```

The maximum-cardinality matching concept is described in the [SciPy 1.15.3 graph routine source and docstring](https://github.com/scipy/scipy/blob/v1.15.3/scipy/sparse/csgraph/_matching.pyx). This tool uses its own small standard-library augmenting-path implementation, not SciPy or its Hopcroft–Karp method. It runs a bounded polynomial search over the explicit graph. Output match cardinality is a bound over a frozen physical roster, not a predicted probability.

- **Pass:** the confirmed graph admits every demand; its witness contains only observed yes states.
- **Fail:** even the optimistic graph cannot assign every demand. A returned shortage witness lists a subset of demands and its exact possible-spare neighbor set; there are fewer spares than demands in that subset. That deficiency proves failure under the frozen roster even if all unknown edges were resolved favorably.
- **Indeterminate:** only the optimistic graph admits every demand. The proposed assignment's unresolved edges identify a specific route to checking stock or approvals, not a guarantee that resolving those observations favorably is possible. A different complete assignment may also exist.

An overall pass requires every declared scenario to pass; a definite failure outweighs an unresolved case. An empty or malformed input is not a pass. Exit 0 means all declared cases pass, 1 means failure or hold, 2 means malformed manifest. A witness can be checked without trusting the solver: confirm distinct action/unit pairs in the relevant graph, or reconstruct all possible neighbors of a named deficient subset and count the deficit.

## Reproduce the synthetic audit

Save the three source files in a scratch directory. Run the CLI and inspect the JSON decisions before making any procurement change.

```console
$ python3 spare-compatibility-audit.py spare-compatibility-fixture.json
```

The table below is extracted from actual local execution on January 2, 2027. The four service actions, four spare units, stock and pair approvals are entirely fictional. No physical inventory was queried and no system serviced.

| Case | Required | Confirmed maximum | Optimistic maximum | Decision |
| --- | ---: | ---: | ---: | --- |
| Two-part reassignment | 2 | 2 | 2 | Pass |
| Stock and compatibility unknown | 1 | 0 | 1 | Indeterminate |
| Only eligible unit unavailable | 1 | 0 | 0 | Fail |
| Two-part deficit | 2 | 1 | 1 | Fail |

The first case finds flexible to local-only unit and restricted to flexible unit, proving a complete assignment. The second identifies the uncertain unit with both missing availability and unresolved eligibility. The third's deficiency certificate has one demand, zero possible units, shortfall one. The fourth has one confirmed matching but a definite shortage for the unmatched demand. The command exited 1, as intended. Run `python3 test-spare-compatibility-audit.py` to repeat five locally passing tests, including 600 seeded small matrices checked by independent exhaustive enumeration of assignments; each generated witness was checked for uniqueness and graph validity, and failure certificates for exact neighbor sets. This validates the arithmetic under the model boundary only.

## Use the witness in a maintenance or procurement decision

Choose cases from [failure-domain architecture](/writing/size-hpc-capacity-by-failure-domain/) and the actual service roster. Include degraded operating modes, maintenance windows when another unit is already reserved, and correlated cases only if supported by the planned decision horizon. A failing subset directs the buyer toward an additional compatible unit or documented approved service alternative for that subset rather than excess generic stock. An indeterminate case should first trigger stock reconciliation and written compatibility approval, not an order based on an assumed yes edge. Record provenance, expiry, source of each state, evidence reviewer and authorized restoration process against the private register. Re-run after a stock reservation, replacement revision, supplier commitment, failure-domain or horizon change.

An affirmative matching does not establish replacement time, incident probability, technician availability, transport, warranty coverage, hardware safety, or recovery time objective. Before returning hardware to service, have qualified personnel follow approved vendor procedures and independent acceptance gates for exact identity/firmware, connectivity, representative workload and failure isolation. Use the [cluster acceptance guide](/guides/cluster-acceptance/) to tie that evidence to workload release. If the new service plan cannot pass, retain the last approved inventory/maintenance plan and hold the affected release; don't modify production equipment based on the offline model.
