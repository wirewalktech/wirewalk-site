---
layout: post
title: "Qualify LACP member loss against HPC storage service requirements"
seo_title: "HPC Storage LACP: min_links, Flow Distribution and Failover Tests"
description: "Validate a Linux 802.3ad bond's active aggregator, directional flow distribution and minimum-bandwidth service contract under isolated member-loss trials."
summary: "Separate active-aggregator capacity from individual carrier, verify the traffic distribution of real storage clients and decide when reduced bandwidth is an acceptable degraded service."
date: "2027-01-01T19:31:30-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-lacp-storage-service-admission/
tags: [HPC, Ethernet, LACP, Bonding, Storage Networking, Reliability, Benchmarking]
content_type: Technical guide
domain: High-speed networking
reference_topics: [networking, storage, reliability, benchmarking, architecture-procurement]
---

An HPC storage-facing host with two Ethernet uplinks may have them bundled into an IEEE 802.3ad link aggregation. The interface can look healthy while using fewer members than the architecture counted on. It is also possible for the bundle to keep working after a failure while losing so much service capacity that an entire checkpoint wave misses its time budget.

A procurement acceptance plan must decide whether reduced-capacity operation is useful, how the system detects an unacceptable aggregate, and which actual flows benefit from multiple members. A link aggregation is not necessarily a substitute for independent RDMA rails or application-supported multipathing; this procedure specifically targets conventional IP traffic over an Ethernet bundle. It is a documented hardware procedure, not an observed LACP event or storage benchmark.

The primary source baseline is the [Linux 6.12 bonding driver documentation](https://docs.kernel.org/6.12/networking/bonding.html), the [iproute2 6.15.0-1 ip-link manual](https://manpages.debian.org/trixie/iproute2/ip-link.8.en.html) and the [iperf3 3.18-2+deb13u2 manual](https://manpages.debian.org/trixie/iperf3/iperf3.1.en.html). Commands apply to the stated Linux model and must be adapted for the installed versions and supported switch implementation.

## Decide what the bundle represents

An active physical link, membership in a compatible aggregation group, participation in the currently selected aggregator, carrier assertion for the bond, and successfully completed file operations are different observations. Check all five. For example, a wiring or configuration error might place a physically active port in a different logical group, so the nominal wire speeds cannot all be counted as usable.

The Linux documentation describes 802.3ad aggregation selection policies, including stable and bandwidth-based choices. The selected aggregator is not promised to contain every attached member; matching partner information and the actual selected group's state are part of acceptance. A pair of independent switches does not automatically establish a supported multi-chassis aggregation either. Review the precise vendor mechanism and its failure assumptions, or use separate supported paths.

The Linux min_links option in 802.3ad mode controls the minimum active member count before carrier is asserted for the bond. The default zero, which is equivalent to one in this respect, allows carrier with an active aggregator even if only one link remains. A larger value can deliberately withhold carrier when the selected aggregate falls below the required member count. It is a member-count policy, not a measured throughput threshold. A switch may have its own minimum-links setting or other policy; check the actual interaction separately.

Consider a modeled two-member bundle with 100 Gbit/s links and a declared minimum service demand of 120 Gbit/s. Even an ideal surviving single member has a nominal line-rate ceiling of 100 Gbit/s, so one remaining member cannot meet that demand. Whether deliberately dropping logical carrier is correct depends on the rest of the topology and storage availability contract: an alternative path may carry the service, or dropping the bond might turn a tolerable degradation into a complete service outage. This is a decision to make before failure, not a generic recommendation to choose min_links equal to two.

## Confirm the live group identity

On a reserved staging host with an approved administrative connection independent of the test bundle, identify the storage-facing bond and members. The following commands only read state. They do not select members, modify carrier or change switch policy.

```bash
: "${BOND:?Set the authorized Linux bond interface}"
ip -V
ip -details link show dev "$BOND"
cat "/proc/net/bonding/$BOND"
for option in mode miimon lacp_rate ad_select min_links xmit_hash_policy slaves
do
    printf '%s: ' "$option"
    cat "/sys/class/net/$BOND/bonding/$option"
done
```

These are Linux bonding-driver interfaces. A failed read or missing field is not a clean check. Inspect the reported active aggregator, member identity, member state, local and partner information where exposed, and the effective Linux parameters. Obtain the switch's operational LACP and membership readback through the approved device-specific procedure. Confirm that the partner state and member mapping correspond to the design. Avoid inferring reachability of a remote storage target from carrier monitoring alone.

Collect per-member link counters before and after each controlled load step. The following command is suitable for a declared physical member with its own interface identity:

```bash
: "${MEMBER:?Set the approved member interface}"
ip -s link show dev "$MEMBER"
```

Keep the direction of each measurement. Host transmit distribution and host receive distribution can differ, because each endpoint or switch makes its own forwarding decision. Counter increases are not exclusively attributable to the test if the interface is shared. Isolate the traffic or report the ambiguity; retain errors and resets rather than subtracting unrelated counter epochs.

## Prove which flows can spread across members

Linux 6.12 describes multiple transmit hash policies. Layer 2 plus layer 3 can distribute traffic based on link and network addresses; connections to the same particular peer are not guaranteed to spread. Layer 3 plus layer 4 can include transport ports for unfragmented TCP or UDP; a single connection is still placed on one member. The documented layer3+4 policy also has a compliance caveat for mixed fragmented and unfragmented traffic in one conversation. Do not change hash policy without reviewing those implications and the switch design.

Use an isolated peer under network-owner approval. If iperf3 is available, a short bounded TCP control helps distinguish single-flow from multi-flow behavior. This is not a storage benchmark. Run the server bound to its test address and on an approved test port; the one-off flag exits after serving a client; also limit idle time, the requested test duration and the process lifetime with GNU timeout. Start a new server for each trial.

```bash
# Approved isolated peer; start before each trial.
: "${TEST_SERVER:?Set the reserved peer address}"
timeout --kill-after=5s 75s iperf3 -s -1 -B "$TEST_SERVER" -p 5202 --idle-timeout 60 --server-max-duration 10
```

```bash
# Staging client; compare one and eight TCP streams in separate trials.
: "${TEST_CLIENT:?Set the authorized client address}"
: "${TEST_SERVER:?Set the reserved peer address}"
# Approved aggregate test bitrate in bits/s; 0 would disable pacing.
: "${TOTAL_BPS:?Set the approved total test rate in bits/s}"
if [[ ! "$TOTAL_BPS" =~ ^[1-9][0-9]{0,11}$ ]] || (( TOTAL_BPS < 8 )); then
    printf 'Invalid approved test bitrate\n' >&2
    exit 2
fi
iperf3 --version
iperf3 -c "$TEST_SERVER" -B "$TEST_CLIENT" -p 5202 -t 10 -P 1 -b "$TOTAL_BPS"
# Restart the isolated server before this command.
iperf3 -c "$TEST_SERVER" -B "$TEST_CLIENT" -p 5202 -t 10 -P 8 -b "$((TOTAL_BPS / 8))"
```

Verify the selected address actually routes through the test bond. A separate reverse-direction trial with the same settings and -R, after restarting the one-off server, helps expose switch-side or peer-side hash behavior. The iperf3 bitrate target applies to each stream, so divide the approved aggregate target among eight streams; pacing is a target, not a hard wire-rate cap. Reserve the offered traffic capacity before the test, start with one stream, and omit the multi-flow step unless the network owner authorizes the load. Use per-member counter windows, both sender and receiver observations, and completion/errors. Bytes spread across multiple members in the many-flow trial do not imply that a single filesystem connection will use both links. Conversely, one member dominating a small number of flows does not establish a failed aggregator: the selected hash can legitimately collide.

Repeat using the real client implementation with bounded test files and known-answer verification. Some storage protocols use one shared connection, while another supported client configuration may use several. Measure the actual mix of peers and connections rather than assuming that the theoretical number of jobs equals the number of distinct flows.

## Accept behavior during loss and restoration

Use the actual intended service class and never manipulate links on a production cluster. Only a network operator should interrupt one approved member on the isolated staging rig; retain independent access and an approved rollback to restore the port. Include a stable healthy reference and a healthy return state. Define whether the proposed architecture should preserve a degraded service or declare loss of service, according to the validated alternate path and workload policy.

| Isolated test case | Observations | Gate |
| --- | --- | --- |
| Healthy group | Identity of active members, directional per-member counters, valid application file operation. | Sufficient validated aggregate service and correct data. |
| One member unavailable | Selected aggregator, bond carrier, alternate-path action if applicable, affected operation completion and errors. | Behavior follows the declared minimum-service policy within the agreed recovery window; no corrupt output. |
| Member restored | Membership and partner readback, application recovery, service at the restored workload level. | The bundle has recovered the required capacity, not merely carrier. |
| Multiple flows and different peers | Actual client session/flow mix and directional distribution. | Intended service capacity is demonstrated for the workload, not inferred from summed line rates. |

For staging storage tests, use distinct artificial data, verify readback and completion of the complete operation, and retain errors including any failed or resumed requests. Record what happened to unaffected flows and completed operations. A correct application abort and retry may be acceptable if documented; an apparent continued operation with a wrong result is not. If restoration does not satisfy the healthy control, quarantine the affected resource and retain logs for provider support. Re-admission follows the same verified workflow after a NIC, bonding driver, switch firmware or partner-policy change.

Primary references: [Linux 6.12 bonding](https://docs.kernel.org/6.12/networking/bonding.html), [ip-link 6.15.0](https://manpages.debian.org/trixie/iproute2/ip-link.8.en.html), [iperf3 3.18](https://manpages.debian.org/trixie/iperf3/iperf3.1.en.html), reviewed January 1, 2027.

Read next: [GPU fabric ECMP hash entropy](/writing/ecmp-hash-entropy-gpu-fabrics/), [NFS nconnect workload validation](/writing/nfs-nconnect-workload-validation/), [Storage Scale multihomed storage path validation](/writing/gpfs-multihomed-storage-arp-source-routing/), [GPU fabric breakout port identity](/writing/gpu-fabric-breakout-port-identity/).
