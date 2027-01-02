---
layout: post
title: "Qualify optical module power state before admitting GPU fabric links"
seo_title: "Linux ethtool Optical Module Power Policy and GPU Fabric Admission"
description: "Distinguish optical module power policy, operational state, administrative state and carrier when accepting pluggable Ethernet optics for GPU clusters."
summary: "Use read-only host evidence and a bounded staging matrix to avoid mistaking an intentional low-power state for an optical fault."
date: "2027-01-01T18:32:45-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/gpu-optics-module-power-state-admission/
tags: [HPC, GPU, Ethernet, Optics, ethtool, Linux, Reliability]
content_type: Technical guide
domain: High-speed networking
reference_topics: [networking, os-kernel, reliability, architecture-procurement]
---

A newly installed high-speed Ethernet module can fail a readiness check because the check asks the wrong question. A transceiver's host-configured power policy is not the same as its present power mode, and neither establishes that the Ethernet link is passing frames. This distinction matters particularly when accepting multiple interfaces on a GPU node or a breakout assembly: the administrative state of one interface may not explain the power state of a module shared with another interface.

The [Linux 6.12 ethtool netlink reference](https://kernel.org/doc/html/v6.12/networking/ethtool-netlink.html#module-get) describes optional policy and operational-mode attributes. The host CLI below follows the [ethtool 6.1 manual](https://manpages.debian.org/bookworm/ethtool/ethtool.8.en.html), rather than assuming every vendor builds every option into its platform. This is a documented acceptance procedure, not a measured optical qualification. No NIC, optical module, switch or live cluster was exercised.

## Keep four states separate

The useful observation is a tuple, not a single pass/fail light:

| Layer | Evidence | Question it answers |
| --- | --- | --- |
| Host policy | Module-policy query | How is the host configured to manage module power? |
| Present module state | Operational mode returned by driver | Which of the supported power modes is reported now? |
| Interface administrative state | Link flags and approved port map | Does the host intend the interface to operate? |
| Data path | Carrier, supported speed, FEC, traffic proof | Is the intended link ready for service? |

Linux 6.12 defines a high-power policy and an automatic policy. Under automatic control, the host transitions the module when the first associated interface is enabled and when the last associated interface is disabled. The operational mode field is only reported for an inserted module, and both fields are optional. An absent field cannot be interpreted as low power. A failed query can instead mean a missing capability, insufficient access or an incompatible userspace/driver combination.

High power is a mode, not a measurement of watts, module case temperature, laser output or supported reach. A high-mode reading is also not evidence of a valid negotiated link. Compare the detailed inventory against the supplier's supported module, adapter and switch configuration instead of extrapolating from the interface speed alone.

## Establish inventory before gathering readings

Work in an isolated acceptance allocation or with ports reserved for maintenance on a test node. Confirm the installed Linux kernel, ethtool build, NIC driver/firmware, Ethernet link mode, exact module identification and supported breakout topology. The port-to-module mapping comes from the hardware inventory and the platform's documented topology, not simply a common name prefix.

If the adapter supports several interfaces on one module, record all of them. Include the remote switch port, planned lane arrangement and exact transceiver part/revision. Protect serial numbers, physical location identifiers and timestamps if the record will be shared outside the operating team. Do not release the node to the workload scheduler while the acceptance exercise is incomplete.

The commands below are read-only and must target the approved interface name. Capture each command's output and exit status separately in a restricted acceptance record. On a platform with a different CLI, use the manufacturer's equivalent read-only command.

```bash
: "${IFACE:?Set the approved Ethernet interface}"
uname -r
ethtool --version
ip -details link show dev "$IFACE"
ethtool -i "$IFACE"
ethtool --show-module "$IFACE"
ethtool -m "$IFACE"
ethtool "$IFACE"
ethtool --show-fec "$IFACE"
```

The `--show-module` request concerns module parameters; the `-m` request reads supported module information. They do not replace one another. EEPROM decoding and instrumentation support differ among drivers and module standards. Do not attempt arbitrary EEPROM writes if a read is unavailable. Preserve the fact that the query was unsupported rather than silently filling a report column with a nominal value.

## Acceptance matrix for the automatic policy

Specify the observed article's scope in terms of the installed implementation. A test administrator should operate the hardware's supported port controls only on an isolated rig, with the other end accounted for and no active traffic or job relying on the links. Do not disable a production interface to collect this matrix.

For hardware where the power policy is exposed and documented, qualify these cases on the same module. The expected module readings in this table describe the Linux automatic-policy contract when the relevant state has settled; the link checks are additional decisions, not guaranteed outcomes.

| Controlled case | Expected module policy/state under auto | Independent evidence |
| --- | --- | --- |
| All associated interfaces disabled | Auto / low | Inventory remains identifiable where management access allows; carrier is not expected as a readiness proof. |
| First associated interface enabled | Auto / high | Record transition duration; check the enabled interface's own carrier and negotiated settings. |
| Second interface enabled on a shared module, where supported | Auto / high | Verify both members' intended physical identities independently. |
| First interface disabled while another uses the module | Auto / high | Confirm the remaining interface's service is unaffected within the acceptance contract. |
| Last interface disabled | Auto / low | Verify the associated-interface map and final settled module report. |

The platform documentation must supply or bound the settling interval. Do not invent a universally acceptable transition time. Set the site's timeout before the test, capture the actual sequence and record any delayed or unavailable state as an unresolved readiness condition.

An optional negative control is a separate, documented high-policy case on a module explicitly supported in that mode. Unlike automatic mode it is intended to keep the module high. This is not a proposal to force high power on an unknown module; electrical compatibility, host power/thermal limits and vendor instructions remain mandatory. Obtain an approved restoration procedure before changing anything.

## Interpret the combinations

The following cases are diagnostic branches, not asserted observations from field systems:

- Auto, low and all associated interfaces disabled: consistent with the automatic-policy design. It is not by itself a defective optic.
- Auto, high and carrier absent: verify interface identity, peer settings and physical-layer evidence. The module power transition occurred or is reported complete; link training may still fail.
- A missing power mode: retain the absent value, the command status and the supported-interface documentation. A missing module, unsupported reporting and management-path failure all deserve different handling.
- High with an unexpectedly disabled sibling: inspect the shared-module map; an enabled associated port can be the intended explanation.
- A stable link with an unsupported power-mode query: record the functional qualification separately. A contractual requirement for telemetry may still be unmet.

Do not use interface flags as a substitute for readback. A transient observed during transition should be retained with its timestamp but should not be classified as a failed stable state until the defined settling boundary. Repeat with the intended qualified module and firmware revision if a hardware or driver change is proposed.

## Admit based on the service contract

A module setting test does not certify optical receive sensitivity, BER, FEC margin, or sustained fabric payload. After state transitions complete and the original approved configuration is restored, recapture both ends of the link, verify the baseline settings, and carry out the agreed FEC/counter-delta and representative GPU communication tests in staging. Include any unaffected sibling interface in the verification. Do not return the node to its admission queue on a single high-power reading.

The acceptance evidence should include the module and port map, platform build identity, state matrix, transition observations, query-support status, per-link readiness checks and the disposition of every unverified condition. A supplier that cannot demonstrate the required diagnostic surface has not automatically supplied a broken module, but may have supplied an incomplete operational interface. Resolve that before treating the monitoring or maintenance contract as complete.

Primary references: [Linux 6.12 ethtool MODULE_GET and MODULE_SET](https://kernel.org/doc/html/v6.12/networking/ethtool-netlink.html#module-get) and [ethtool 6.1 CLI manual](https://manpages.debian.org/bookworm/ethtool/ethtool.8.en.html). Documentation checked January 1, 2027. Driver-specific hardware behavior must be validated against the installed combination.

Read next: [GPU fabric breakout port identity](/writing/gpu-fabric-breakout-port-identity/), [Qualify GPU fabric optics with FEC](/writing/qualify-gpu-fabric-optics-with-fec/), [Certify MPO fiber lanes before GPU fabric activation](/writing/certify-mpo-fiber-lanes-before-gpu-fabric-activation/).

Related engineering method: [Qualify GPU fabric optical lanes by directional loss and measurement uncertainty](/writing/gpu-optical-lane-loss-uncertainty-admission/).
