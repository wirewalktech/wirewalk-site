---
title: "Zeek: turn a connection into an investigation trail"
category: "Detection"
tags: ["Zeek", "Network telemetry", "DNS", "TLS"]
summary: "Use connection identifiers to connect evidence while keeping the limits of passive visibility explicit."
date: "2025-07-01"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "Zeek Network Investigation: Connections, DNS and TLS Evidence"
description: "Follow a connection through Zeek logs, DNS and TLS metadata. Build repeatable investigations while accounting for passive visibility limits."
---

An alert rarely explains the whole connection. An analyst also needs to know what preceded it, which service answered and what followed. Zeek's connection and protocol logs provide that context when the signature alone leaves questions open.

## Begin with a known capture

On a host with Zeek installed, process an approved synthetic PCAP from a clean output directory:

{% include terminal-figure.html key="zeek-network-investigation-context" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```bash
mkdir -p ./zeek-lab-output
cd ./zeek-lab-output
zeek -r ../approved-test.pcap LogAscii::use_json=T
```

</details>

This writes local logs. It does not send traffic or validate the location of a production sensor. Zeek documents the workflow in its [quick start](https://docs.zeek.org/en/v8.2.1/quickstart.html).

Choose a fixture whose endpoints and expected protocols are known. A large unexplained capture is a poor first test because it makes missing evidence difficult to recognize.

## Follow one connection

Inspect a compact view of JSON connection records:

```bash
jq -c '{uid,origin:."id.orig_h",destination:."id.resp_h",
  port:."id.resp_p",proto,service,duration}' conn.log
```

The [connection-log reference](https://docs.zeek.org/en/current/reference/logs/conn.html) explains the fields and the connection UID. Use the UID to locate related protocol records where that field is present. Preserve sensor identity and time context when combining records from multiple systems.

Ask a specific question: did this host query a name and then connect to an unexpected service? The DNS answer and the subsequent destination can support a hypothesis. They do not prove that the same process or user caused both actions without additional endpoint evidence.

<figure class="lab-figure"><img src="/assets/diagrams/zeek-network-investigation-context.svg" alt="Two Zeek connections, a DNS lookup and a following TLS connection, each with its own uid shared between conn.log and its protocol log, and no uid linking the two." width="960" height="460" loading="lazy" decoding="async"><figcaption><strong>One uid per connection.</strong> Each row is one connection whose logs share a uid; the highlighted gap between the rows is the join the analyst has to make by host, time and DNS answer.</figcaption></figure>

### Try it on your own system

In the output directory from the fixture run, take the uid of the first DNS record and pull every record that carries it:

```bash
uid=$(jq -r '.uid' dns.log | head -n 1)
jq -c --arg u "$uid" 'select(.uid == $u)' conn.log dns.log
```

Expect one `conn.log` record and at least one `dns.log` record. The connection the host makes next has a different uid, so the lookup and the connection are joined by `id.orig_h`, time order, and an address in the DNS `answers` field that equals the later `id.resp_h`.

## Know what encryption removes

TLS can leave useful connection and handshake metadata while hiding application contents. Visibility varies with protocol and configuration. A missing HTTP log for an encrypted connection is not, by itself, a sensor failure.

Likewise, traffic that never traverses the observation point cannot appear in the logs. Capture loss, asymmetric routing, and mirror oversubscription can create partial records. Investigate those conditions before interpreting absence as proof that communication did not happen.

## Build a repeatable analyst exercise

Prepare a small scenario containing a DNS lookup, an allowed web request, and a connection to a lab-only destination. Ask a second operator to reconstruct the sequence using the logs and the documented queries. Record which claims can be established and which require endpoint or identity records.

Then repeat on the live monitored path using approved harmless traffic. Verify that the logs reach the analyst's system within the agreed window and remain queryable after rotation.

## Avoid turning metadata into certainty

A large transfer is not automatically exfiltration. A new destination is not automatically malicious. Use inventory, business purpose, endpoint process information, and access records to test the hypothesis.

Document which questions the logs can answer and where encryption or sensor placement leaves gaps. See [encrypted traffic visibility](/writing/encrypted-traffic-detection-boundaries/) for the complementary sensor-placement review.
