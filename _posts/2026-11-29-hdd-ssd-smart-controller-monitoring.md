---
title: 'HDD and SSD monitoring with SMART, NVMe and RAID controllers'
date: 2026-11-29 06:00:00 -0500
category: Storage
tags: [Storage, Linux, SMART, NVMe, RAID]
summary: Map filesystem targets to physical drives, collect the health signals each storage layer exposes, and turn them into alerts an operator can act on.
seo_title: HDD and SSD Health Monitoring with SMART, NVMe and RAID
description: A practical Linux and HPC guide to SMART, NVMe health logs, RAID controller telemetry and drive health alerting.
---

A filesystem can keep serving data while a drive develops unreadable sectors, a spare takes over, or an SSD consumes its endurance budget faster than planned. Each condition calls for a different response. Start by establishing which layer can report it and how to locate the affected device.

## Map the filesystem to the hardware

Record the filesystem target or disk ID, the storage host, logical volume or RAID group, controller, enclosure and bay, and the drive serial number or WWN. For NVMe, record the controller identity and the namespace identifiers where applicable. A device name such as `/dev/sdb` can change after a reboot. A RAID virtual disk can represent several drives and may expose only a fraction of their telemetry.

An HBA, software RAID, hardware RAID and an external array each expose a different collection path. Use the supported management interface for the installed controller or appliance. It should identify physical drive state, predictive failures, degraded groups, spare activation, rebuild progress and cache protection. On redundant paths, deduplicate the physical drive while retaining path errors and controller events separately.

## Collect a baseline without starting tests

On Linux, these examples read inventory and health data. Use the device names from your own inventory and the access permissions required by your platform.

```bash
lsblk -o NAME,TYPE,TRAN,MODEL,SERIAL,WWN
sudo smartctl --scan-open
sudo smartctl -x -j /dev/sdX
sudo nvme smart-log /dev/nvme0 -o json
```

For a MegaRAID-compatible configuration, smartmontools can address a physical drive through a supported controller using `-d megaraid,N`. Use the controller inventory to resolve the device index and confirm the returned serial against the intended bay. Support depends on the controller, driver and drive protocol. Where passthrough is unavailable, use the supported controller or array interface and mark the missing attributes explicitly in the monitoring system. [smartctl manual](https://manpages.debian.org/bookworm/smartmontools/smartctl.8.en.html) · [nvme-smart-log manual](https://manpages.debian.org/bookworm/nvme-cli/nvme-smart-log.1.en.html)

Preserve collection time, device identity, firmware and parser version. Decode the `smartctl` exit status as a bitmask so a device health finding and a failed read produce different alerts. Store collection freshness alongside the data so loss of telemetry becomes visible. Stagger polling across enclosures and check the effect on drive standby and controller load before setting the fleet cadence.

## Watch the signals that change the response

| Where | Watch | What to check next |
|---|---|---|
| SATA HDD | Growth in pending, reallocated or offline uncorrectable sectors where the drive reports them. Failed self-tests. | Check kernel I/O errors and redundancy. Correlate the physical drive with the affected group before scheduling service. |
| SAS HDD or SSD | Protocol-specific error counters, grown defects where exposed, temperature and self-test logs. | Compare counter changes with the device baseline and enclosure events. |
| SATA SSD | Wear or life remaining, media errors and workload counters defined by the drive vendor. | Confirm attribute units and direction for the exact model and firmware. Forecast replacement from the observed trend. |
| NVMe SSD | Critical-warning bits, available spare and its threshold, percentage used, and media/data-integrity errors. | Decode the warning, check error changes and temperature, then map the controller to every affected namespace and service. |
| Controller or array | Physical drive state, logical volume degradation, rebuild progress, protected write-cache status and path errors. | Identify lost redundancy and affected services. Check stalled rebuilds and whether related targets share a controller or enclosure. |

An NVMe percentage-used estimate can reach or exceed 100. Use it to plan endurance replacement alongside the vendor policy and service impact. On ATA drives that expose an interface CRC count, check for new increments around link resets and inspect the cable, backplane and controller path. Historical totals need a baseline. Record gaps and resets when a drive is replaced or a counter is cleared. [NVM Express specifications](https://nvmexpress.org/specifications/) · [smartctl attribute and log reference](https://manpages.debian.org/bookworm/smartmontools/smartctl.8.en.html)

## Alert on impact and corroborate before replacing

Page for lost redundancy with additional faults in the same failure domain, a critical drive condition that threatens availability, or a controller failure affecting active I/O. Send growing wear and isolated noncritical trends to planned maintenance with capacity and spare checks. Group an enclosure or controller incident so dozens of downstream targets do not page independently.

A useful alert names the host, enclosure, bay, serial, affected filesystem targets, timestamps and changing fields. Capture the controller and filesystem state before the replacement. Confirm the physical identity again at the enclosure, then follow the platform replacement procedure and check that redundancy and service latency recover.

Self-tests and controller patrol reads belong on a coordinated schedule. Check device support, protect peak workload periods, and account for rebuilds and other background scanning. Store the completion status and log, including interrupted tests. A clean health summary is one signal in an incident. Pair it with I/O errors, latency and filesystem state.

For SSD space reclamation and filesystem-driven investigation triggers, see [SSD discard and monitoring triggers across parallel filesystems]({{ '/writing/ssd-trim-parallel-filesystem-monitoring/' | relative_url }}).
