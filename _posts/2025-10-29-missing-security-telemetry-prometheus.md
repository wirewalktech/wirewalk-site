---
title: "Missing security telemetry: monitor the silence as well as the alerts"
category: "Detection"
tags: ["Prometheus", "Monitoring", "SIEM"]
summary: "A quiet dashboard can mean no incidents, a broken producer, or a source that vanished from inventory."
date: "2025-10-29"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "Prometheus Security Monitoring: Missing and Stale Telemetry"
description: "Detect missing security telemetry with Prometheus freshness checks, source inventory and alert-chain tests that distinguish silence from normal activity."
---

What should happen when a security sensor goes quiet? A failed target, a reachable collector receiving stale data and a source missing from discovery need different checks. Keep an independent inventory of expected sources so one disappearing from the dashboard still raises attention.

## Distinguish three failure states

A known target can be down. A known target can be reachable but stale. A target can be missing from discovery entirely. One uptime graph does not cover all three.

Use an inventory of required sensors and log producers. Include ownership, expected event cadence, and maintenance rules. Compare observed sources against that inventory rather than deriving the entire expectation from whatever happened to report today.

**A sensor that was up and saw nothing.** The U.S. Government Accountability Office's [report on the 2017 Equifax breach](https://www.gao.gov/assets/700/694347.pdf) (GAO-18-559) describes a device that inspected network traffic for malicious activity. Its digital certificate had expired about 10 months before the breach, and while it stayed expired, encrypted traffic passed through uninspected. The attackers began extracting data on May 13, 2017, and ran approximately 9,000 queries over an encrypted connection. The attack lasted about 76 days. It was discovered on July 29, after an administrator replaced the certificate, inspection resumed, and signs of the intrusion showed up. The device was not down. It had stopped producing the evidence it was there to produce, and nothing was watching for that.

## Express freshness explicitly

Prometheus documents `absent_over_time` and time functions in its [query reference](https://prometheus.io/docs/prometheus/latest/querying/functions/). For an exporter that you implement to publish the most recent event time, illustrative expressions are:

{% include terminal-figure.html key="missing-security-telemetry-prometheus" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```promql
(time() - security_last_event_timestamp_seconds{source="storage-audit"}) > 900
```

</details>

```promql
absent_over_time(security_last_event_timestamp_seconds{source="storage-audit"}[15m])
```

`security_last_event_timestamp_seconds` is an example metric, not a built-in metric supplied by a storage vendor or Prometheus. The first expression detects old values; the second detects no samples for the explicitly named source. Neither automatically enumerates every missing source in a changing fleet.

<figure class="lab-figure"><img src="/assets/diagrams/missing-security-telemetry-prometheus.svg" alt="A grid of three failure states against a target-down check, a freshness expression and absent_over_time, showing which check fires for each state." width="960" height="440" loading="lazy" decoding="async"><figcaption><strong>Which check fires.</strong> Read across each row; a source missing from discovery is caught only by a rule that already names it, which is why the inventory has to live outside Prometheus.</figcaption></figure>

The 15-minute window is illustrative. Select the threshold from the system's real event behavior and response requirement. A genuinely idle source needs a heartbeat or controlled validation event rather than an assumption that user activity is continuous.

## Test the alert chain

In a lab, stop the event producer while leaving the exporter running. Confirm the stale-event alert. Then stop the exporter and confirm missing-sample or target-down behavior. Finally remove the source from discovery and verify that inventory reconciliation still identifies it.

These tests isolate different failure modes. If the third condition becomes invisible, the monitor still has an absence problem.

## Carry enough context to act

An alert should name the producer, last event time, last successful collection, owning team, and a short diagnostic procedure. A generic “no data” notification encourages responders to guess whether the event source, network, parser, or query failed.

Preserve maintenance windows with expiry. A permanent silence created for a temporary outage can make the monitoring system look healthy for months.

## Check timestamps and delivery

Clock skew can make a producer appear fresh or stale incorrectly. Compare event time with ingest time and monitor clock synchronization independently. Confirm that alert routing reaches a staffed destination using an approved test notification workflow.

Test the response to each failure: a missing source, stale data and an unavailable target. Keep the expected-source inventory independent of the systems it is checking. Apply the same approach to [storage audit pipelines](/writing/storage-audit-evidence-pipeline/).
