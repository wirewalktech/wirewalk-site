---
layout: post
title: "Validate RoCEv2 GID, VLAN and MTU selection before load testing"
seo_title: "RoCEv2 GID Index, VLAN Interface and RDMA MTU Troubleshooting"
description: "A read-only method to verify GID type, source IP and interface mapping and distinguish Ethernet MTU from the RDMA path before training tests."
summary: "Resolve the intended RDMA session identity first; a successful ping or healthy PFC counters cannot prove it selected the right interface."
date: "2026-12-26T12:00:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/rocev2-gid-vlan-mtu-validation/
tags: [RoCE, RDMA, GID, VLAN, MTU, GPU]
content_type: Troubleshooting runbook
domain: High-speed networking
---

A RoCE host with multiple VLAN interfaces, addresses and RDMA ports may have several valid-looking global identifier (GID) entries. Suppose a training job reaches its peers over TCP for initialization but stalls when creating RDMA queue pairs. Before tuning buffers or congestion control, establish that the provider selected the intended network identity. The problem can be deterministic even when a normal IP ping succeeds.

The command scope is Linux with an RDMA-capable Ethernet NIC. The [NVIDIA MLNX_OFED 24.04-0.6.6.0 guide, section 3.3.1.6.2](https://docs.nvidia.com/nvidia-mlnx-ofed-documentation-v24-04-0-6-6-0.pdf#page=103) documents the GID table and its sysfs paths. Check equivalent behavior for the installed driver and provider, especially when using inbox rdma-core rather than MLNX_OFED.

## Make a per-port mapping

On each relevant endpoint, capture the installed interface names, link layers, IP assignments and GID table. Use an account with read access. The loop below prints available entries without changing their order or contents. Missing files are evidence of unavailable support, not valid identifiers; do not use an entry solely because its index matches another host.

```bash
rdma link show
ip -br link
ip -br address
ip -d link show
for port in /sys/class/infiniband/*/ports/*; do
  [ -d "$port/gids" ] || continue
  [ -r "$port/link_layer" ] || continue
  printf '\n%s: %s\n' "$port" "$(cat "$port/link_layer")"
  for entry in "$port"/gids/*; do
    [ -f "$entry" ] || continue
    i=${entry##*/}
    type=$(cat "$port/gid_attrs/types/$i" 2>/dev/null) || type=unavailable
    netdev=$(cat "$port/gid_attrs/ndevs/$i" 2>/dev/null) || netdev=unavailable
    printf '%s %s %s %s\n' "$i" "$(cat "$entry")" "$type" "$netdev"
  done
done
```

A GID represents a network identity at the RDMA layer, not an arbitrary node number. The slot can be associated with an Ethernet device's IP address, including a VLAN device. Multiple entries can represent the same address with different RoCE types. RoCEv2 carries IP/UDP on the wire, unlike RoCEv1's Ethernet-based encapsulation; a routed design needs the intended version. For a connected queue pair, the selected source GID's type determines the RoCE mode in the documented driver. With RDMA connection manager, the provider resolves the source identifier using connection/routing context instead.

Maintain a matrix: host, adapter/port, GID value/type/index, actual associated netdev, VLAN, IP/prefix, expected peer and fabric plane. A numeric index alone is not a stable identity across configuration changes.

## Confirm the actual source route and MTU

Use the intended remote data-network address and local data-network source address. The following shell variables are site-specific; set them to existing authorized endpoints. These queries are not a traffic generator. If the interface or route differs from the matrix, stop before testing.

```bash
: "${PEER:?set authorized peer IP}"
: "${SOURCE:?set local data-plane IP}"
: "${IFACE:?set expected physical or VLAN interface}"
ip route get "$PEER" from "$SOURCE"
ip -d link show dev "$IFACE"
ibv_devinfo -v
```

Check the Linux netdev MTU, the switch path's permitted frame size including tags/encapsulation, and the RDMA port's active/max MTU as different quantities. Do not insert the Ethernet jumbo MTU as a verbs path MTU; RDMA messaging has its own supported path values and header overhead. Record the actual QP negotiation or provider-selected MTU where exposed. A successfully routed small IP packet only verifies the IP path under that source and size, not an offloaded RDMA QP or GPU-memory path.

## Perform a one-variable reserved canary

With the peer operator, compare a small host-memory RDMA canary using the intended addresses/provider context, then a larger transfer, then the same pattern with the supported GPU-direct path if that is the deployment requirement. Do this under an isolated reservation with finite duration and session count. Use the installed test utility's own help for binding syntax; the available options vary across perftest/vendor builds and connection modes.

Retain the chosen HCA/port and GID from the test logs, source/destination map, active path MTU if available, operation success and data validation. Correlate NIC RDMA counters with the expected port and with peer counters on the test path. Use exact driver, firmware, rail and provider identity; do not infer RDMA success from TCP socket connectivity.

If small operations fail, inspect route, VLAN and GID selection before congestion. If only larger transfers fail or become erratic, investigate path MTU and physical errors, then queue policy and data-validation results. If one address family works and another fails, confirm peers selected a compatible GID type and routed address family; avoid masking the mismatch by permanently pinning a numeric index.

## Change control and acceptance

A fixed numeric GID index may be useful for a tightly scoped diagnosis but is hazardous as a global persistent override. Restore the original job-scoped configuration after each test. If the physical VLAN, IP settings or MTU need changing, coordinate both endpoints and all relevant switches in one approved maintenance plan with recorded original settings and an out-of-band recovery path. No production configuration changes are required for the initial evidence collection.

Accept only when the session uses the intended physical port, address family, RoCE version and path, completes correctness checks at the planned message sizes, and remains stable across the agreed workload. Then investigate [RoCE congestion](/writing/roce-congestion-ecn-pfc-investigation/) or [UCX transport selection](/writing/ucx-transport-gpu-memory-debugging/) if throughput remains below expectation. This guide is documentation-reviewed; the commands have not been run against a real RoCE cluster here.

[More in the HPC engineering field library](/guides/engineering-field-library/#fabric-storage).

Related engineering method: [Verify UDP destination identity on multirail HPC control endpoints](/writing/hpc-udp-packet-destination-identity-qualification/).
