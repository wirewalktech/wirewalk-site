---
layout: post
title: "Qualify GPU fabric optics with FEC, not just link-up status"
seo_title: "400G and 800G Fabric Optics: FEC, Optical Margin and Acceptance Testing"
description: "A physical-layer acceptance worksheet for high-speed GPU Ethernet links: optical lane telemetry, FEC interval counters, port identity and fault isolation."
summary: "Distinguish a live link from a healthy link by recording optical and coding-layer evidence at both ends under controlled traffic."
date: "2026-12-26T12:00:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/qualify-gpu-fabric-optics-with-fec/
tags: [GPU Infrastructure, Ethernet, Optics, FEC, Acceptance Testing]
content_type: Technical guide
domain: High-speed networking
---

A new cluster can pass link discovery while one optical lane is marginal. Forward error correction (FEC) may be repairing physical-layer errors well enough that packet loss has not become visible to the application. That is precisely why link state and nominal rate are inadequate acceptance criteria. The goal is neither zero corrected codewords at any cost nor tolerance of an increasing uncorrectable count. It is a defensible physical-layer baseline for the installed adapter, switch port, module and medium.

This procedure addresses the physical link, not payload efficiency or storage-fabric behavior. See [measuring the optical payload gap](/writing/measure-the-payload-gap-in-optical-fabrics/) and [RoCE congestion investigation](/writing/roce-congestion-ecn-pfc-investigation/) for those layers.

## Establish the identity and reference envelope

For each endpoint, record switch name and port, NIC PCI address, firmware, breakout configuration, negotiated mode and lane count, module part and revision, cable or patch-panel path, and temperature. Do not compare a passive copper cable against an optical module's received-power table. For optics, use the manufacturer specifications for the exact module/application mode, not generic 400G or 800G labels. Both transmitter and receiver limits matter: receiver overload is also a failure. A link with separate transmit and receive measurement references needs the correct direction and lane mapping.

A first-pass optical screen uses the compatible transmitter minimum output, specified receiver minimum input, and engineering reserve, all in the same power representation. Subtract estimated fiber, connector, splice and any patch-panel loss. For a multi-lane module, respect whether the data sheet specifies lane, aggregate, average or optical modulation amplitude. Never mix those quantities or treat digital optical monitoring (DOM) estimates as calibrated insertion-loss measurements.

| Evidence | Question answered |
| --- | --- |
| Module identifiers and mode | Are the matched endpoints qualified for the actual reach and lane mapping? |
| Tx/Rx power per lane and temperature | Is one direction or lane unusual against its own limits and peers? |
| Active FEC and correction deltas | Is coding-layer recovery changing during sustained traffic? |
| Uncorrectable blocks and MAC errors | Are errors escaping repair or affecting frames? |
| Flap history and negotiated mode | Did the link retrain, downshift or become unavailable? |

## Read the Linux endpoint without changing its settings

On an authorized node, substitute the existing physical Ethernet interface. Run these queries on a validated Linux driver/ethtool stack (modern netlink FEC statistics support is not universal). Output names and privileges vary. `ethtool -m` reads module data where the module and driver support it; do not use write, reset, or link-setting options.

```bash
IFACE=enp65s0f0
date -u +%FT%TZ
ethtool --version
ethtool -i "$IFACE"
ethtool "$IFACE"
ethtool -m "$IFACE"
ethtool --include-statistics --show-fec "$IFACE"
ethtool -S "$IFACE"
ip -s link show dev "$IFACE"
```

If the FEC query reports unsupported statistics, obtain equivalent read-only vendor NIC and switch telemetry; missing is not zero. Capture the switch peer in the same time window with its vendor-supported port, optics and FEC commands. Do not add the transmit end's and receive end's counters to produce a fabricated per-link error rate. They may have different units, clock boundaries and reset histories.

The Linux [ethtool netlink specification](https://docs.kernel.org/networking/ethtool-netlink.html#fec-get) distinguishes corrected FEC blocks, uncorrectable blocks, and optional corrected bits; it also documents when lane-level statistics are absent. The [ethtool manual](https://man7.org/linux/man-pages/man8/ethtool.8.html) documents the queries above. Corrected blocks are not corrected bits, and multiplying or dividing by an assumed codeword length does not recover a bit-error rate. Calculate rates as interval count divided by elapsed time, and only compute ratios when the matching total received codeword/bit denominator is available and documented.

## Compare idle, loaded and post-load intervals

Use an isolated reservation and selected bidirectional workload within a preapproved non-production test path. Capture monotonically increasing snapshots at both ends, first idle, then during fixed offered load and finally after it stops. Preserve full raw results and counter labels. Mark negative differences as reset, wrap or interface replacement until proven otherwise. Do not silently clamp them to zero. A link with no application traffic still may transport idle codewords; do not infer coding-layer denominator from the benchmark payload bytes.

Record application correctness and throughput independently. If one lane or direction has anomalous correction growth, repeat at the same module temperature and load. If multiple physical links behave similarly only when the receiver is saturated elsewhere, look beyond optics before replacing equipment. Conversely, repeated uncorrectable growth, physical error growth or instability under agreed test conditions should block acceptance pending diagnosis.

## Isolate without manufacturing a second problem

First review installation, reach and qualification records. In an approved maintenance window, isolate only one variable: replace the suspect cable/module using a known qualified spare, or move a lane pair to a qualified equivalent test port. Preserve before/after identity and measurements. Do not unplug a live shared training fabric, force FEC off, or request an unsupported mode simply to see whether a link improves.

If the anomaly follows the module/cable, retain the evidence for physical inspection or RMA. If it remains on the port with qualified replacements, investigate the cage, host/switch PHY, firmware and breakout assignment. For contamination or cleaning, follow the module and connector vendor's safety/handling procedure. Reinstall the known-good supported configuration if the change fails; restore the approved topology and verify negotiated rate, counters and the workload again.

A useful acceptance record includes the serial-bound physical inventory, all three measurement intervals, peer-port evidence, documented vendor-specific limits and reproducible workload results. Establish alert bands from the specified physical standard and observed healthy population, not a universal FEC number copied from another generation. This is a source-reviewed diagnostic protocol; no optical hardware measurements were made for this article.

[More in the HPC engineering field library](/guides/engineering-field-library/#fabric-storage).
