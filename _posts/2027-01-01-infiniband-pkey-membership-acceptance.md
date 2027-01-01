---
layout: post
title: "Qualify InfiniBand partition membership before admitting HPC tenants"
seo_title: "InfiniBand P_Key Partition Acceptance: Membership and Isolation Tests"
description: "Audit InfiniBand partition keys by endpoint and test positive and negative RDMA paths before admitting HPC workloads."
summary: "A proposed acceptance procedure for InfiniBand partitions that separates membership bits, per-port indices, control connectivity and transport tests."
date: "2027-01-01T09:23:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/infiniband-pkey-membership-acceptance/
tags: [HPC, InfiniBand, RDMA, Fabric, Acceptance testing]
content_type: Technical guide
domain: High-speed networking
---

A healthy InfiniBand link is not evidence that two GPU jobs have the intended partition relationship. If a procurement specification requires restricted connectivity between user groups, validate the partition policy independently of link speed, subnet manager availability or IP reachability.

**Evidence:** documentation-based engineering procedure for InfiniBand, with a locally executed logical fixture below. The physical tests have not been performed on an HCA. Reference configuration semantics were checked against NVIDIA UFM Enterprise 6.15.2; confirm the release and active subnet manager on your fabric before applying them.

## Know what is being checked

An InfiniBand P_Key has a base partition number in its lower 15 bits and a full-membership flag in the high bit. Two endpoints with the same nonzero base partition can communicate under the membership rule if at least one holds full membership. Two limited members of that partition are not a positive control. A table slot number is local to a port; identical keys can reside at different indices.

The subnet manager distributes membership. NVIDIA's UFM 6.15.2 reference describes OpenSM's automatic default partition, including behavior when the partition file cannot be read. A missing file is not equivalent to deny-by-default. Inspect the active configuration and **effective** endpoint tables, not merely a copy of a proposed partition file.

Partition enforcement is not encryption, authorization to use a remote service, isolation of shared compute memory or protection of the control network. Evaluate the remaining threat model separately.

## Read-only inventory

Obtain the intended mapping from an authorized fabric administrator. Produce one row per endpoint, port GUID and physical or virtual function; include the base partition, expected full or limited membership, and local table index. Include storage-facing adapters and spare nodes, not just compute hosts. Keep this inventory in an access-controlled location.

Use the installed vendor's read-only P_Key table viewer, or the RDMA verbs API: the rdma-core manual documents `ibv_query_pkey(context, port_num, index, &pkey)` returning network-byte-order data. Query the supported table range for each active InfiniBand port and convert with `ntohs` before decoding. Treat an API error as unknown, not an empty key. For a virtual function, inventory the table presented to that function; it need not match physical indices. This is a read-only step; do not write to sysfs or reconfigure the subnet manager.

Compare the effective snapshot with the policy and repeat after an approved topology or failover change. Investigate unexpected default membership, missing expected keys and unintended full membership before running any cross-node tests.

## Check the membership rule locally

This small fixture checks the expected logical relation only. These are invented partition values for this test, not captured hardware data.

```python
def compatible(a, b):
    low_a, low_b = a & 0x7fff, b & 0x7fff
    return low_a != 0 and low_a == low_b and bool((a | b) & 0x8000)

cases = [(0x8123,0x8123,True), (0x8123,0x0123,True),
         (0x0123,0x0123,False), (0x8123,0x8456,False),
         (0x8000,0x0000,False)]
for a,b,want in cases:
    actual = compatible(a,b)
    assert actual == want
    print(f"{a:#06x} {b:#06x} {'compatible' if actual else 'not compatible'}")
```

The following result was obtained by running that Python fixture in an isolated local environment.

```text
$ python3 pkey_rules.py
0x8123 0x8123 compatible
0x8123 0x0123 compatible
0x0123 0x0123 not compatible
0x8123 0x8456 not compatible
0x8000 0x0000 not compatible
```

## Physical validation in an isolated acceptance fabric

Use only explicitly allocated endpoints and a lab subnet whose partition policy was approved beforehand. Configure bounded tests using the installed perftest release's documented P_Key index option, `--pkey_index`. On each endpoint select its own index. Use an approved and independently working control-plane connection; record exactly which endpoint device, port and index the test process selected. Stop a test that exceeds the agreed deadline rather than repeatedly retrying. Do not use customer data.

| Pair | Required observation |
| --- | --- |
| Same partition, both full | Successful controlled RDMA operation |
| Same partition, full/limited | Successful controlled RDMA operation |
| Same partition, both limited | No successful RDMA data operation |
| Different partitions | No successful RDMA data operation |
| Re-run the positive control | Success, ruling out a general outage |

Run each negative test with a verified positive control before and after. A connection failure is otherwise ambiguous: a dead control path, misselected device, unavailable memory registration or software mismatch can all prevent traffic. Record the transport result and available partition-related diagnostics, rather than relying on a failed ping. Unexpected success is a release blocker. A failure for the wrong reason is inconclusive.

Return the lab to its approved policy through the fabric change process and re-inventory every affected port. Do not turn a negative result into an emergency configuration edit on a production subnet.

## Primary references and related engineering

- [NVIDIA UFM Enterprise 6.15.2 manual, partition configuration appendix](https://docs.nvidia.com/nvidia-ufm-enterprise-user-manual-v6-15-1.pdf#page=340).
- [NVIDIA Infra Controller documentation, full and limited InfiniBand membership](https://docs.nvidia.com/infra-controller/documentation/configuration-day-1/infini-band/infini-band-partitioning).
- [NVIDIA NCCL 2.32.3 documentation, P_Key environment variables and local table indexing](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html#nccl-ib-pkey).
- [rdma-core ibv_query_pkey manual](https://www.man7.org/linux/man-pages/man3/ibv_query_pkey.3.html).
- [linux-rdma perftest upstream manual](https://github.com/linux-rdma/perftest/blob/master/man/perftest.1).
- Related: [InfiniBand error-counter deltas](/writing/infiniband-error-counters-deltas-not-totals/) and [LID budget and LMC](/writing/infiniband-lid-budget-lmc/).
