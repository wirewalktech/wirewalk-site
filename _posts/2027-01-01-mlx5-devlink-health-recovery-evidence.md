---
layout: post
title: "Capture mlx5 devlink health evidence before returning a GPU node to service"
seo_title: "ConnectX devlink Health: GPU Fabric NIC Diagnostics and Recovery Acceptance"
description: "Use mlx5 health reporters to identify queue and firmware failures, preserve recovery evidence and requalify a GPU node after a NIC incident."
summary: "Separate driver recovery status from restored application service using read-only reporter evidence and matched acceptance tests."
date: "2027-01-01T08:05:00-05:00"
category: Fabric
author: Wirewalk Engineering
author_url: /writing/
permalink: /writing/mlx5-devlink-health-recovery-evidence/
tags: [GPU, Ethernet, RDMA, ConnectX, Linux, Reliability]
content_type: Technical guide
domain: High-speed networking
---

A GPU rank can report a communication failure even though the adapter later reports healthy. The queue or firmware recovery that cleared the immediate error might have interrupted in-flight work, changed the effective path or left an application waiting for a timeout. Do not let an automatic recovery count serve as a substitute for a test of the service that failed. This guide follows the upstream Linux 6.16 mlx5 devlink documentation and proposes staging checks; no physical ConnectX recovery was executed.

## Establish the identity of the failing endpoint

Record the GPU job or service identifier, member rank, time window and host error. Establish the intended rail, the associated RDMA device, the PCIe identity and the switch port before attributing the failure. A multiport board can expose several interface names or functions; a reporter selected only by the name of an arbitrary Ethernet interface can refer to the wrong device. Preserve both the running firmware and the stored firmware fields when present: they need not be equal after a staged update.

The [upstream mlx5 reference](https://docs.kernel.org/6.16/networking/devlink/mlx5.html) identifies health reporters for transmit, receive, firmware and fatal firmware conditions. They expose different callbacks and describe distinct recovery mechanisms. These are upstream driver interfaces; distributions can backport changes and proprietary stacks can vary. Confirm the version and the reporters actually registered on the node before interpreting absent output.

## Collect the least disruptive evidence first

The commands below illustrate read-only inspection on an authorized staging or diagnostic node. Set the variables from verified interface and PCI function identity. Start with the inventory rather than guessing a BDF. The local `devlink` version should support the operations for the installed kernel.

```bash
uname -r
devlink -V
devlink dev show
devlink port show
rdma link show
devlink dev info "$DEVLINK_DEVICE"
devlink health show "$DEVLINK_DEVICE"
devlink health show "$DEVLINK_DEVICE" reporter tx
devlink health show "$DEVLINK_DEVICE" reporter rx
```

Collect the timestamped results immediately after the failure and again after an agreed interval, along with supported device and switch statistics. Record health state, error and successful recovery counts and automatic recovery settings where exposed. Do not clear the counters or reproduce the fault merely to make a clean dashboard.

On supported hardware, `devlink health diagnose "$DEVLINK_DEVICE" reporter tx` and the equivalent `rx` query can provide queue evidence. The upstream documentation notes that those diagnostics may produce no useful output when the relevant interface is down. An empty response is not proof of no fault. Firmware diagnostics and dump collection have different access restrictions; a dump request can generate a new diagnostic capture even if no stored capture exists. Have the owner approve and retain sensitive dumps in a restricted location, rather than collecting or publishing them by default.

The [devlink netlink interface specification](https://docs.kernel.org/netlink/specs/devlink.html) documents distinct commands for reporting, configuration and recovery. Do not use reload, flash, dump clear or recover operations as passive inventory. In particular, the mlx5 fatal firmware recovery may recreate driver state or reset firmware. The runbook for the hardware and driver release should govern the action, not a generic troubleshooting script.

## Requalify the service and the rail

| Evidence before incident | Question after recovery |
| --- | --- |
| Device and path identity | Is the intended function and rail still present and selected? |
| Queue health and errors | Are there recurring failures during a matched test window? |
| Link/fabric telemetry | Are rate, negotiated mode and expected port membership unchanged? |
| Transport baseline | Do the same endpoints meet their agreed message-size latency and throughput requirements? |
| End-to-end test | Does a short constrained collective or data-path test finish with verified results? |

Start with an idle, drained node and a short, approved two-endpoint test. Repeat the known-good transport workload, then the smallest reproducible distributed application or collective. Keep the prior message sizes, duration, placement, software stack and acceptance limits fixed. If an operation was ambiguous during the original incident, recover or restart the application according to its own supported contract. Do not count a recovery command as application-level success.

## Admission and rollback

Prevent new scheduler allocations on the incident node until the approved tests and monitoring window pass. An operator should stop immediately on repeat device errors, changed rail identity, a degraded alternate-path result or incorrect application output. Restore the supported approved driver/firmware combination or keep the node out of service if it fails the acceptance criteria; avoid blind resets in an allocated cluster. Any corrective update needs its independently reviewed maintenance and rollback plan.

Related: [PCIe error and link width diagnosis](/writing/pcie-aer-link-width-gpu-nic-diagnostics/), [ConnectX firmware management](/writing/connectx-firmware-management-mft/) and [physical rail identity](/writing/nccl-physical-rail-identity-audit/).

Related engineering method: [Separate RDMA asynchronous events from application recovery](/writing/hpc-rdma-async-event-recovery-qualification/).
