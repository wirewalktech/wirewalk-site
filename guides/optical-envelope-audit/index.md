---
layout: resource
title: "GPU fabric optical power envelope planning audit"
seo_title: "GPU Optical Link Budget Audit: Low-Power and Overload Envelope"
description: "Screen directional passive optical lanes at design time against approved average receive-power windows, guard bands and component loss uncertainty with a tested offline Python manifest."
parent_url: /guides/engineering-field-library/
parent_title: HPC engineering field library
nav_section: guides
eyebrow: Downloadable procurement tool
permalink: /guides/optical-envelope-audit/
---

An optics bill of materials can satisfy a nominal distance and still lack a defensible receive-power envelope. A longer path risks insufficient received power; a short path with high launch power can also exceed a receiver's approved operating window. Both directions and every active lane matter, not the module average. This offline audit is for **design-envelope screening**, before physical acceptance. It complements the [directional optical measurement uncertainty guide](/writing/gpu-optical-lane-loss-uncertainty-admission/), which addresses estimated loss from paired diagnostics after installation.

Download the [Python optical envelope audit](/assets/lab-tools/optical-envelope-audit.py), [synthetic known-answer manifest](/assets/lab-tools/optical-envelope-fixture.json), [reproducible tests](/assets/lab-tools/test-optical-envelope-audit.py), and [MIT license](/assets/lab-tools/LICENSE.txt). Python 3 standard library only. The script works offline on a small JSON file; it neither controls optics nor polls switches, and it does not select or approve modules, cable lengths or attenuators.

## Define the planning boundary

Juniper's [QFX5700 Switch Hardware Guide, September 30, 2026, pp. 86–87](https://www.juniper.net/documentation/us/en/hardware/qfx5700/qfx5700.pdf) describes worst-case analysis using transmitter and receiver specifications. Here the arithmetic is extended to a two-sided, interval-based **average optical power** planning screen: subtract a bounded passive loss from a bounded launch power and compare to a separately approved receive window. In logarithmic units, dBm is absolute power relative to 1 mW; subtracting a loss in dB produces received dBm.

A vendor link budget is not interchangeable with this screen. For example, the [NVIDIA MMA4Z00-NS400 SR4 400G OSFP transceiver specification, rev. 1.7, section 4.4](https://docs.nvidia.com/mma4z00-ns400-400gb-s-single-port-osfp-400gb-s-multimode-sr4-50m-transceiver.pdf) separately specifies average optical power, OMAouter, transmitter eye closure and stressed receiver sensitivity. Its minimum average power is informative; being above it alone is not evidence of conformance. The audit cannot substitute an OMAouter receiver-sensitivity value for an average-power threshold or combine those unlike quantities. The guide deliberately supplies **no vendor-specific numerical thresholds**. All fixture inputs are fictional.

Establish an approved engineering receive window from exact part-number/revision, supported interface and measurement definitions; if the available product guidance cannot support a defensible lower and upper screening threshold, hold outside the tool. If the path is amplified, wavelength-converting or includes active devices, do not use this additive passive-loss model. Confirm support at both ends for the intended data rate, modulation, fiber type, connector and lane mapping, reach, patch topology, breakout and temperature envelope. Receiver overload, damage, and a narrower operating target are different thresholds; do not copy a damage threshold into an operating window.

## Construct an independent lane register

An explicit, direction-qualified lane roster matters. A path may cross multiple fibers, connectors and splices. Assign the distinct component IDs once per path with a reviewed loss interval at the relevant wavelength and reference planes. Make sure a component certificate does not already include another listed component's loss. Duplicate labels in one lane are rejected, but the script cannot detect double-counted physical assemblies under different labels or discover an omitted component not present in the expected roster. Keep the approved cable schedule and calibrated or contract-specified bounds separately.

```text
Direction A -> B, lane i
 launch interval       passive loss intervals        receive window
    [Tlo, Thi]  ->   cable + patch A + patch B   ->  [Rlo, Rhi]
 reverse direction B -> A uses its own launch range,
 lane identity, loss register and receive window.
```

Use integer millidB for loss/guard and integer millidBm for absolute optical power (one thousandth of a dB/dBm) to avoid binary floating comparisons. If a source gives a decimal interval with more than three decimals, round its lower endpoint down and upper endpoint up for conservative enclosure; round an approved acceptance window inward or derive it exactly. A calculated millidecibel coordinate does not assert instrument precision. With separately derived bounds, the broadest envelope ignores possible dependency between component loss and launch; treating these quantities as independent for bounding can be conservative. Do not apply a probabilistic interpretation or claim all extreme combinations occur.

| Manifest field | Purpose |
| --- | --- |
| revision, unit, metric | Sanitized design revision; literal millidecibel and average-optical-power |
| expected_lanes / lanes | Direction-qualified independent lane IDs and corresponding rows |
| tx_mdbm | Closed launch power interval |
| rx_allowed_mdbm | Closed approved receiver screening window |
| rx_guard_mdb | Nonnegative guard, applied inward at each end of the window |
| expected_components / components | Exact reviewed passive-component roster and closed loss interval per component; null when unresolved |

The generic guard is symmetric. For asymmetric project reserves, narrow the reviewed receiver window by those amounts before export and use an additional guard only if separately intended. Do not count the same risk margin twice. An absent lane or component, or a supplied null loss, yields an indeterminate row. The tool rejects unexpected/duplicate rows, missing or unknown fields, negative loss, non-integer values and guard bands that invert the window. It requires at most 512 lanes with up to 64 components per lane and at most 1 MiB of input, and limits magnitudes to 1,000,000 integer units. Names are sanitized syntax, not anonymization; keep production identifiers and fabric maps private.

## Calculate and classify exact interval bounds

Let total minimum loss be the sum of the component lower endpoints, and maximum loss be the sum of their upper endpoints. Subtract the maximum from the minimum launch to find the receive lower bound, and subtract the minimum from the maximum launch to find the upper bound. For receiver guard g, the inward window is [Rlo + g, Rhi − g].

If the predicted receive interval is wholly inside this guarded window, the arithmetic screen passes (inclusive boundary); if wholly below, it fails-low, and if wholly above, it fails-high. Crossing either boundary produces an indeterminate result. A fail-high describes exceeding the **declared guarded limit**, not necessarily hardware damage. Report lower headroom as the predicted receive minimum minus guarded lower threshold and upper headroom as the guarded upper threshold minus predicted maximum. A negative minimum headroom indicates that the available bounds do not prove the lane safe under this policy; it is not necessarily an observed out-of-spec optical level.

The overall screen passes only if every expected lane passes; a definite failing lane fails the bundle, otherwise unresolved evidence means hold. This is an eligibility gate for subsequent reviewed installation and acceptance, not physical certification. Exit 0 = all declared lanes pass, 1 = hold or fail, 2 = invalid manifest.

## Reproduce the synthetic planning check

Save both downloads in a scratch directory and run:

```console
$ python3 optical-envelope-audit.py optical-envelope-fixture.json
```

The following fields were read from actual local execution on January 2, 2027. All inputs and limits are synthetic; no optics or GPU fabric was exercised. The fictional guarded receive window is −4.5 to +1.5 dBm for every lane.

| Direction/lane | Predicted RX (dBm) | Lower / upper headroom (dB) | Decision |
| --- | --- | --- | --- |
| A-B:1 | −2.8 to −0.7 | +1.7 / +2.2 | Pass |
| A-B:2 | −4.8 to −1.9 | −0.3 / +3.4 | Indeterminate |
| B-A:1 | +2.4 to +3.2 | +6.9 / −1.7 | Fail-high |
| B-A:2 | Unresolved | Not calculated | Indeterminate, missing patch-B |

The overall result is fail, exit 1. The first direction's first lane cannot compensate for the opposite direction's definite high-side failure. A procurement screen based only on maximum loss might approve the third row incorrectly. The fourth has an explicit unknown and cannot be improved by assuming zero loss. Run the downloadable tests with `python3 test-optical-envelope-audit.py` in the same scratch directory. Five tests passed, including 600 seeded small interval cases with exhaustively enumerated integer launch and loss values. The enumeration supports the arithmetic and classifier under the stated constraints; it is not calibration or compliance evidence.

## Turn a hold into a concrete commissioning plan

Before placing a fabric order, attach the separate signed part-number/firmware compatibility matrix, lane mapping, optical reference planes, component bounds and their provenance, approved operating envelope, and transport/workload performance criteria. Audit each distinct physical direction under relevant environment and reach assumptions; repeat after design changes. An indeterminate row requires better bounded evidence or an approved revised design, not deletion from the roster. Do not replace an unknown minimum loss with a nominal loss just to pass the upper-power gate.

If the screen fails, suspend that candidate's design approval and ask qualified optical engineering staff to resolve the exact end-to-end configuration through the approved compatibility and safety process. Do not add or remove live optical components or look into connectors. No optical adjustment or hardware-control procedure is provided. Any supported redesign must repeat both directional checks and be explicitly documented.

After authorized build, perform independent calibrated physical lane measurements at the specified reference points under the approved safety and handling procedures. Retain per-lane digital diagnostics as supplementary evidence, not a substitute for calibrated results or the test methodology required by the product. Verify link mode, FEC behavior, error counters, stability, data integrity and representative workload performance at the agreed conditions. Use the [GPU optics FEC qualification](/writing/qualify-gpu-fabric-optics-with-fec/), [MPO lane certification](/writing/certify-mpo-fiber-lanes-before-gpu-fabric-activation/) and [cluster acceptance guide](/guides/cluster-acceptance/) for these separate gates. Keep failed lots and old accepted configurations intact for the documented restoration path. Repeat admission after a module, fiber, lane or route change. The offline worksheet is an engineering conversation aid, not a warranty or a measurement of commissioned service.
