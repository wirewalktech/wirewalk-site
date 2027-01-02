---
layout: post
title: Verify UDP destination identity on multirail HPC control endpoints
seo_title: 'HPC UDP Multirail Control: IP_PKTINFO and Truncation Checks'
description: Decode Linux IPv4 packet destination and ingress-interface metadata and reject missing ancillary or truncated discovery datagrams.
summary: A native loopback fixture distinguishes two addresses bound to one UDP endpoint and validates ancillary and payload truncation failures.
date: "2027-01-02T02:33:32-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-udp-packet-destination-identity-qualification/
tags: [HPC, UDP, Linux, Multirail, Networking, Packet identity]
content_type: Technical guide
domain: High-speed networking and control-plane operations
reference_topics: [networking, os-kernel, reliability, observability, benchmarking]
---

On multirail HPC nodes, control traffic and bulk traffic can deliberately use different interfaces. A small application-owned UDP discovery or health service that binds to all IPv4 addresses can receive requests sent to several local identities through the same socket. A peer address tells the service who sent a request, but not the destination address used by that request or the receiving interface. A successful discovery response alone does not prove that the test reached the intended network. If the software is expected to distinguish addresses or preserve an address-associated reply policy, the actual receive metadata must be part of acceptance before the fabric carries valuable scientific work.

This guide addresses an IPv4/Linux datagram application that explicitly controls its own socket code; it does not assert that MPI, RDMA connection management, NCCL or a vendor management protocol uses this mechanism. It also does not determine whether a route is the desired physical high-speed path. Linux [ip(7), man-pages 6.20](https://man7.org/linux/man-pages/man7/ip.7.html) indexes the dedicated [IP_PKTINFO(2const) socket-option manual](https://man7.org/linux/man-pages/man2/IP_PKTINFO.2const.html), which documents IP_PKTINFO: with this socket option enabled, an application can receive an ancillary record at IPPROTO_IP level for incoming packets on datagram sockets. The [in_pktinfo(2type) structure documentation](https://man7.org/linux/man-pages/man2/in_pktinfo.2type.html) specifies the receiving interface index, the preferred local source address for replies (ipi_spec_dst) and the destination address from the packet header (ipi_addr). Those address fields can differ, particularly for broadcast or multicast; depending on routing, the preferred source may belong to a different interface. The source peer address and any reply-routing policy are separate pieces of evidence.

The [recv(2) and recvmsg(2) manual](https://man7.org/linux/man-pages/man2/recvmsg.2.html) defines message flags including MSG_TRUNC for a payload truncated because of insufficient receive buffer and MSG_CTRUNC for ancillary data discarded because of insufficient control buffer. The [Python 3.12 socket API](https://docs.python.org/3.12/library/socket.html) exposes recvmsg and CMSG_SPACE, whose returned size accounts for control-message padding. Always check flags before interpreting a partially received protocol frame or ancillary record.

## Specify the endpoint contract

Consider a test pool in which rail A and rail B are on separate network interfaces. A discovery listener may use one wildcard socket, while a distinct management listener has another port and tighter access policy. Give every intended service address an explicit mapping to cluster-local interface identity and workload class. Validate the mapping in the correct network namespace. Linux interface indices have namespace-local scope and can change after interfaces are removed or recreated. Retain labels that are stable enough for the infrastructure inventory, such as assigned local address, device identity and relevant VLAN association; indices are runtime observations of that inventory, not permanent rack identifiers.

Record the expected address type (unicast here), protocol version, payload length or bound, request identifier and target generation. On receive, check the payload and metadata independently. Check both flags first. Search ancillary records by level and type rather than assuming that every record is a packet-info record. If exactly one matching record is required by the contract, reject missing or duplicate records. Validate its structure length before unpacking. The example uses native byte order for the interface index and literal four-byte network-order address fields; it does not convert the address bytes to native-order integers.

| Receive observation | What it means |
| --- | --- |
| Source address and port | Remote address associated with the received datagram, not a reliable authenticated identity |
| Wildcard local bind address | Where the listening socket accepts traffic, not the packet's target |
| IP_PKTINFO address and index | Kernel-reported IPv4 header destination, preferred reply source and ingress interface metadata |
| Complete protocol payload and no truncation flags | Candidate message is complete, not necessarily valid |
| Inventory and route correlation on the target pool | Evidence of the intended endpoint and routing domain for the tested traffic |

With multicast, broadcast, policy routing, NAT, namespaces, and VRFs the address/interface relationships may be different. The fixture deliberately does not exercise those cases. Do not infer a physical port on a bond, a switch route, RoCE GID selection or an authenticated sender from IP_PKTINFO alone. If a program needs a particular reply source or egress, validate that independently at the receiver of the reply. Merely sending a response using a wildcard-bound socket does not establish the return-path contract.

## Reproduce the receive behavior without touching a cluster

Run only in an isolated local network namespace or trusted test environment with no untrusted ingress, because a wildcard bind opens the transient listener on all local interfaces. This fixture uses one local IPv4 UDP listener and one sender in the same namespace. It sends only four tiny, synthetic datagrams to loopback, using an operating-system-assigned port, not a shared fabric. Loopback in the tested Linux environment accepts both 127.0.0.1 and 127.0.0.2. The addresses share one device; they prove destination distinction, not multirail routing. A two-second receive timeout bounds a failing test. Python uses IP_PKTINFO from the installed socket module; verify this constant and recvmsg on your target Linux Python build before testing.

Executed on Linux 6.18.64 and Python 3.12.16. The first two receives use enough ancillary and payload space and verify both preferred-source and header-destination values for these loopback packets. The third intentionally provides no ancillary buffer; the fourth provides an insufficient data buffer. Each failure must be detected by its own flag. The receive buffer used in this code is for individual datagrams, not an estimate of the kernel socket receive queue. Save as pktinfo.py.

```python
import socket, struct

# Linux in_pktinfo: native int ifindex, then two four-byte IPv4 fields.
fmt = "=I4s4s"
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx, \
     socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as tx:
    rx.setsockopt(socket.IPPROTO_IP, socket.IP_PKTINFO, 1)
    rx.bind(("0.0.0.0", 0))
    rx.settimeout(2.0)
    port = rx.getsockname()[1]

    def send_and_receive(dst, anc_len, payload_len):
        tx.sendto(b"generation=9", (dst, port))
        return rx.recvmsg(payload_len, anc_len)

    for target in ("127.0.0.1", "127.0.0.2"):
        data, anc, flags, _ = send_and_receive(
            target, socket.CMSG_SPACE(struct.calcsize(fmt)), 64)
        assert data == b"generation=9"
        assert not flags & (socket.MSG_CTRUNC | socket.MSG_TRUNC)
        entries = [value for level, kind, value in anc
                   if (level, kind) == (socket.IPPROTO_IP, socket.IP_PKTINFO)]
        assert len(entries) == 1 and len(entries[0]) == struct.calcsize(fmt)
        dev, spec_dst, dst = struct.unpack(fmt, entries[0])
        assert dev == socket.if_nametoindex("lo")
        assert socket.inet_ntoa(dst) == target
        assert socket.inet_ntoa(spec_dst) == target
        print("verified local destination:", socket.inet_ntoa(dst))

    _, _, flags, _ = send_and_receive("127.0.0.1", 0, 64)
    assert flags & socket.MSG_CTRUNC
    print("missing ancillary buffer detected: MSG_CTRUNC")
    _, _, flags, _ = send_and_receive(
        "127.0.0.1", socket.CMSG_SPACE(struct.calcsize(fmt)), 2)
    assert flags & socket.MSG_TRUNC
    print("too-short payload buffer detected: MSG_TRUNC")
```

```console
$ python pktinfo.py
verified local destination: 127.0.0.1
verified local destination: 127.0.0.2
missing ancillary buffer detected: MSG_CTRUNC
too-short payload buffer detected: MSG_TRUNC
```

The result demonstrates why a source-address check and the absence of an application exception are not adequate. Both correctly formed datagrams arrived on the same listening endpoint, but their local destinations were distinguishable. The intentional truncation controls expose missing evidence even when the call returned. The code does not measure packet loss, fabric latency, queue capacity or bandwidth.

## Translate into an acceptance test

Use staging hosts with approved, isolated test interfaces and existing addresses. Do not add or move addresses, change system routing, send broadcast probes, or alter production namespace configuration. Have an authorized operator capture read-only interface and route inventory:

```bash
ip -br address
ip -d link show
ip rule show
ip route show table all
ss -uln
```

Those commands are suggested inventory, not an executed target-host transcript. The service must be scoped to approved endpoints and peers, with normal firewall and authentication policy unchanged. If an interpreter lacks the needed option, use the site's supported native/Linux socket implementation rather than assuming a numeric value on another platform.

For a two-rail test, send a distinct challenge identifier and expected address through each approved pair of endpoints. Correlate the producer log, receiver metadata and any separately captured response source and interface evidence. Reject any receipt whose destination is the wrong address for that challenge even if a peer responds successfully. Add a deliberate application-level metadata omission and a deliberately small receive buffer using a private test service; do not overflow a shared network or change the production application. A stale mapping following an isolated test-host reconfiguration should also fail until inventory is reconciled. Any challenge value used here should be synthetic and non-secret.

The acceptance ledger should contain intended rail, target address, namespace identity, actual local address/index, payload validity, generation and expected versus observed response. Before timing a real workload, demonstrate the entire setup with known-answer frames, including wrong-rail and missing-metadata tests. Use authenticated protocol checks separately; these metadata observations do not prove source authenticity. If expected address ownership cannot be established, stop transport benchmarking and correct the inventory or listener design first. Fall back to the previous explicit per-address listener or disabled candidate feature in the isolated service, rather than changing network policy to make an invalid trial pass. Close the temporary sockets after the test.

For more context, [RoCEv2 GID and VLAN admission](/writing/rocev2-gid-vlan-mtu-validation/) checks a different provider boundary, [TCP checkpoint frame integrity](/writing/hpc-tcp-checkpoint-frame-integrity-admission/) examines a byte-stream framing contract rather than UDP, and [storage receive queue backpressure](/writing/hpc-tcp-storage-receive-queue-backpressure/) separates traffic behavior from application acceptance. End-to-end validation must join these layers only where the real application uses them.
