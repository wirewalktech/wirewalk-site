---
layout: post
title: "Qualify the DCB priority chain before admitting RoCE workloads"
seo_title: "RoCE DCB Acceptance: APP, ETS and PFC Priority Mapping"
description: "Audit the host-to-switch classification chain from protocol selector through priority, traffic class and pause policy before accepting RoCE workloads."
summary: "Verify active DCB mappings and per-class behavior, treating ambiguous APP selectors and incorrect traffic-class or PFC policy as admission failures."
date: "2027-01-01T19:31:30-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/roce-dcb-priority-classification-admission/
tags: [HPC, AI Infrastructure, Ethernet, RoCE, DCB, ETS, PFC, Networking]
content_type: Technical guide
domain: High-speed networking
reference_topics: [networking, observability, reliability, benchmarking]
---

A RoCE interface can appear connected and ready, yet the payload traffic may use a different queue from the one the deployment intended. If a PFC policy covers priority three, but the application is classified into priority four or into the wrong traffic class, a diagram of the nominal topology will not identify the mismatch. Operators also need to know whether control traffic has been accidentally placed into a pause domain intended for a specific data class.

This is an admission test for the classification chain in deployments that intentionally use Ethernet Data Center Bridging (DCB). It does not prescribe enabling PFC for all RoCE designs. Use the documented service-class and congestion design of the actual NIC, switch and transport platform; do not mix two vendor designs solely because they use similar feature names. The command baseline is upstream iproute2 6.15.0-1 as packaged in Debian trixie: [dcb](https://manpages.debian.org/trixie/iproute2/dcb.8.en.html), [APP](https://manpages.debian.org/trixie/iproute2/dcb-app.8.en.html), [ETS](https://manpages.debian.org/trixie/iproute2/dcb-ets.8.en.html), and [PFC](https://manpages.debian.org/trixie/iproute2/dcb-pfc.8.en.html). A small declaration checker was locally executed; no NIC, switch, RDMA transport or hardware rate was measured.

## Follow each layer of the intended policy

DCB APP maps traffic classification selectors and protocol identifiers to priorities. The documented selectors include EtherType, transport destination port, and DSCP. A selector is not itself an Ethernet queue. Different consumers of the same protocol can require a deployment-specific classification design, and unsupported or conflicting combinations need provider review before admission.

Enhanced Transmission Selection (ETS) maps priority to a traffic class and provides scheduling configuration for traffic classes. Its documented bandwidth and scheduling fields must be interpreted according to the supported transmission-selection algorithm and hardware implementation, not assumed as rates that every job receives. PFC configuration identifies which priorities have priority flow control enabled. Seeing a correct application priority in one table establishes neither the traffic-class mapping nor the PFC policy.

Take, for illustration only, a hypothetical network with DSCP 24 intended for a designated data class:

| Stage | Data policy | Control policy |
| --- | --- | --- |
| Selector and code | DSCP 24 | DSCP 0 |
| Effective priority | 3 | 0 |
| Intended traffic class | 1 | 0 |
| Intended PFC policy | enabled | disabled |

These mappings are arbitrary design values chosen to make the dependencies visible; they are not a recommendation about a deployed fabric. A traffic class number need not equal its priority number. Include all other intentional traffic classes in the actual contract and confirm whether there are additional switch-side rewrites, Linux traffic control mechanisms, firmware offloads or driver-specific precedence rules.

A subtle configuration defect is possible even when the expected row appears in APP output: the documented APP table may contain multiple priorities assigned to the same selector and protocol ID. Do not grant admission just because the desired mapping occurs somewhere in the dump. Require an unambiguous intended assignment or explicit vendor-documented precedence that has been shown to work on this platform.

## Capture the effective configuration without changing it

On an approved staging node or diagnostic allocation, identify the correct host NIC physical interface and the corresponding switch port from inventory, not a convenient bond or guessed interface name. With a version-compatible iproute2 and sufficient read permissions, the following commands inspect state. They do not configure or reset the interfaces.

```bash
: "${IFACE:?Set the authorized physical network interface}"
ip -V
ip -details link show dev "$IFACE"
dcb -N app show dev "$IFACE"
dcb ets show dev "$IFACE"
dcb -s pfc show dev "$IFACE"
```

Retain the exact timestamp, NIC driver and firmware, interface and port identity, the command results, and the switch port's supported operational configuration readback. A failed command, an empty result whose meaning is not established, or a missing driver capability is inconclusive. An administratively configured policy may not be equivalent to the device's effective operational state. Record which process owns configuration and how the host and switch negotiate or receive it; compare this actual state against the release artifact. Use the operational prio-tc mapping, not the recommended reco-prio-tc mapping, and explicitly record the operational prio-pfc readback for each relevant priority.

The iproute2 PFC manual documents sent-frame request and received-frame indication counters, exposed with statistics or explicit requests. Counter arrays must be mapped using the actual driver's supported documentation: do not infer that an array index corresponds directly to a switch queue or byte volume. Use before-and-after samples and retain the direction. A pause counter does not itself prove harmful blocking, a correct packet priority, or losslessness under stress. Avoid inventing a counter name when the provider exposes another telemetry interface.

## Use a known-answer policy audit

A policy review can fail before the test rig generates traffic. Save this small Python script as dcb-contract.py. It checks synthetic already-normalized records, not parsed live machine output. DSCP values and priorities are intentionally taken from the fictional map above. This test neither models vendor classification precedence nor interprets actual switch output.

```python
from collections import defaultdict

def audit(entries, priority_tc, pfc, expected):
    rules = defaultdict(set)
    for selector, code, priority in entries:
        rules[selector, code].add(priority)
    failures = []
    for selector, code, want_priority, want_tc, want_pfc in expected:
        label = f"{selector}:{code}"
        observed = rules[selector, code]
        if observed != {want_priority}:
            failures.append(f"{label}: priorities={sorted(observed)} expected={[want_priority]}")
            continue
        if priority_tc.get(want_priority) != want_tc:
            failures.append(f"{label}: traffic class mismatch")
        if pfc.get(want_priority) != want_pfc:
            failures.append(f"{label}: PFC mismatch")
    return failures

expected = [("DSCP", 24, 3, 1, True), ("DSCP", 0, 0, 0, False)]
entries = [("DSCP", 24, 3), ("DSCP", 0, 0)]
prio_tc = {0: 0, 3: 1}
pfc = {0: False, 3: True}
for label, es, mapping, pause in [
    ("declared control", entries, prio_tc, pfc),
    ("conflicting selector", entries + [("DSCP", 24, 4)], prio_tc, pfc),
    ("wrong traffic class", entries, {0: 0, 3: 2}, pfc),
    ("wrong pause priority", entries, prio_tc, {0: True, 3: False}),
]:
    failures = audit(es, mapping, pause, expected)
    print(f"{label}: {'PASS' if not failures else '; '.join(failures)}")
    assert bool(failures) == (label != "declared control")
```

The actual local Python 3.12.16 execution on January 1, 2027:

```console
$ python dcb-contract.py
declared control: PASS
conflicting selector: DSCP:24: priorities=[3, 4] expected=[3]
wrong traffic class: DSCP:24: traffic class mismatch
wrong pause priority: DSCP:24: PFC mismatch; DSCP:0: PFC mismatch
```

The checker detects defects in the declared chain. It does not prove that packets were marked correctly, that DSCP was trusted by either endpoint, that packets reached the intended queue, or that actual pause behavior conforms to the map. Collecting live readings still requires a separately reviewed parser and provider-specific evidence. In particular, a rule in the table is not proof that the RDMA runtime requested or emitted traffic with that selector on the wire.

## Validate the path and service behavior in an isolated test

Start with known-good control traffic and one small deterministic data workload. Preserve the intended QoS markings, frame size, physical rail and direction. Record before/after traffic-class counters using the switch and NIC's documented telemetry; retain an approved packet observation where feasible, with only synthetic payloads. Where offloads prevent a host capture from observing the final wire markings, use a supported observation at the relevant boundary rather than guessing.

Then repeat in a reserved test environment at the approved offered-load steps. Exercise one direction at a time before bidirectional or incast tests. Separately run a workload in each intended service class and a mixed-class workload. Compare control-request completion, data-checksum correctness, application completion and the agreed delay and throughput bounds. Do not attempt to induce pause storms or modify QoS, switch buffers or watchdog policy on a production cluster.

Require documented evidence that the actual classification chain matches the plan, that traffic appears in the intended service-class observations, and that the application result remains valid. Packet or queue loss, ECN marking and PFC frame counts require independent provider definitions and must be interpreted against expected behavior at the offered load. The absence of pause frames in an idle or lightly loaded test proves little. The presence of pause frames alone likewise does not establish that the policy is safe.

When results disagree, retain the effective readback and isolate the discrepancy at the selector, marking, classification, queue or pause boundary. Return staging nodes and switch ports to the approved known-good policy through the network owner's supported rollback procedure; repeat the healthy control and hold admission if the discrepancy is unresolved. Do not treat a configuration dump as a lossless-fabric certificate.

Primary references: [iproute2 6.15.0-1 dcb](https://manpages.debian.org/trixie/iproute2/dcb.8.en.html), [dcb-app](https://manpages.debian.org/trixie/iproute2/dcb-app.8.en.html), [dcb-ets](https://manpages.debian.org/trixie/iproute2/dcb-ets.8.en.html), and [dcb-pfc](https://manpages.debian.org/trixie/iproute2/dcb-pfc.8.en.html), reviewed January 1, 2027.

Read next: [RoCE congestion and ECN/PFC investigation](/writing/roce-congestion-ecn-pfc-investigation/), [PFC watchdog containment acceptance](/writing/cumulus-pfc-watchdog-containment-acceptance/), [RoCEv2 GID, VLAN and MTU validation](/writing/rocev2-gid-vlan-mtu-validation/).
