---
layout: post
title: "Audit GPU fabric breakout ports before qualifying optics"
seo_title: "GPU Fabric Breakout Ports: Cage, Lane and Link Identity Audit"
description: "Reconcile switch cages, breakout children and Linux physical interfaces before attributing optical, FEC or RDMA measurements to a high-speed GPU fabric path."
summary: "Keep physical cabling, logical subports and telemetry identities separate with a read-only acceptance procedure."
date: "2027-01-01T09:08:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/gpu-fabric-breakout-port-identity/
tags: [HPC, AI Infrastructure, Ethernet, Optics, Breakout, Cumulus]
content_type: Technical guide
domain: High-speed networking
---

A GPU cluster may have the correct total number of Ethernet links without connecting the intended physical paths. A high-speed switch cage can expose several logical subports after breakout, while one server interface name may represent a physical port, a function of an embedded switch, or a virtual interface. A single transposed breakout branch is enough to invalidate a rail comparison, a failure-domain inventory or a report that assigns FEC errors to the wrong optical path.

This is an identity audit, not a claim about a particular module's optical budget or lane order. The procedure is based on Linux 6.12 devlink documentation and NVIDIA Cumulus Linux 5.6 switch-port documentation; it was not executed on a live fabric.

## Describe the physical path before collecting statistics

For each rail, give the cable assembly a stable identifier. Include the switch and cage label, the configured breakout mode, the logical child, supported number of electrical lanes per child, the assembly's branch identifier, patch-panel positions (if used), endpoint cage and server PCI/interface identity. Obtain approved drawings for the exact switch SKU and cable or optical assembly: ordering of electrical lanes, numbering of optical fibers and OS port names are different namespaces.

The [Cumulus Linux 5.6 switch-port attributes documentation](https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-56/Layer-1-and-Switch-Ports/Interface-Configuration-and-Management/Switch-Port-Attributes/) explains breakout and the platform-dependent options for lanes per port. A model that supports one breakout combination does not necessarily support another using the same nominal aggregate rate. The running port configuration, product support matrix and cable vendor map must agree.

| Evidence to keep | Why it matters |
| --- | --- |
| Chassis, cage and breakout child | Identifies the switch-side termination |
| Lane count and electrical/optical mode | Constrains the supported cable and transceiver choice |
| Cable ID and branch markings | Bridges logical and physical identities |
| Server PCI identity, interface and port flavour | Distinguishes physical NIC from virtual functions or representors |
| Observed peer identity | Helps detect an unexpected termination |

Document both strands or directions when the medium requires them. Never infer laser power or lane assignments solely from a cable's product photograph or port suffix.

## Collect read-only state on both ends

On a dedicated test or acceptance node, select the approved existing interface. Collect these queries if the installed versions and driver support them:

```bash
uname -r
ip -d link show dev "$IFACE"
devlink port show
readlink -f "/sys/class/net/$IFACE/device"
ethtool -i "$IFACE"
ethtool "$IFACE"
ethtool -m "$IFACE"
```

The [Linux 6.12 devlink port specification](https://docs.kernel.org/6.12/networking/devlink/devlink-port.html) defines port flavours used to distinguish physical ports from embedded-switch ports associated with PCI functions. Not all drivers export all attributes. The [ethtool manual](https://man7.org/linux/man-pages/man8/ethtool.8.html) documents the module read, driver inventory and link queries. Unsupported DOM, missing attributes and inaccessible EEPROM information are unresolved evidence, not a pass.

Ask the switch owner for a read-only snapshot of the active breakout and interface mapping, physical inventory and neighbor output; use approved vendor commands for the exact switch release. LLDP can identify a discovered peer when enabled but carries logical identifiers, not necessarily physical fiber position. A neighbor advertised through another path is not proof of a particular optical branch. Reconcile the result with physical cable labels and the approved as-built map.

## Audit the inventory as a one-to-one assignment

Each expected logical child should map to its intended endpoint and rail, except where the architecture explicitly declares a shared physical resource. A parent cage can have several children: do not treat that as an accidental duplicate cage. Instead check uniqueness at child, cable branch and endpoint granularity.

A review should explicitly mark:

- Topology conflicts, including duplicate child-to-endpoint mappings or branches assigned to an unexpected rail.
- Unsupported breakout or optical modes, based on the actual hardware combinations.
- Missing evidence where the driver cannot report the identity and physical records must supply it.
- Shared parent cages or assemblies that create correlated failure domains despite distinct logical links.

Any physical identification or path interruption should be a scheduled, individually authorized lab activity. Do not issue split, unsplit, link-down, loopback, reconnect, EEPROM-write or switch reload commands during inventory collection. If discrepancies appear, freeze the qualification report rather than changing an active switching configuration. Preserve the accepted configuration snapshot and require a separately reviewed change with a known-good rollback before retesting.

## Decide when to move on

Acceptance demands an unambiguous match for all tested paths, signed by the cabling and fabric owners. Only then measure optical power, FEC deltas and traffic under load on that mapped path. A clean BER measurement alone cannot repair an ambiguous identity. Pair the audit with [optical and FEC acceptance](/writing/qualify-gpu-fabric-optics-with-fec/) and the [NCCL physical rail audit](/writing/nccl-physical-rail-identity-audit/) to connect physical engineering evidence to collective behavior without conflating them.

Related engineering method: [Qualify optical module power state before admitting GPU fabric links](/writing/gpu-optics-module-power-state-admission/).
