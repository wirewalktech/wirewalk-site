---
title: "Detection engineering: keep a test that must match and one that must not"
category: "Detection"
tags: ["Suricata", "Snort", "Regression testing"]
summary: "A small fixture library makes rule changes reviewable and keeps false-positive fixes from silently removing coverage."
date: "2025-10-05"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "Detection Rule Regression Tests: Matching and Negative Cases"
description: "Build regression tests for Suricata and Snort rules with expected matches, negative cases, parser checks and separate alert-delivery validation."
---

Before releasing a detection rule, try a legitimate transaction that resembles the suspicious one. The rule needs to catch its target and leave that transaction alone. Keeping both examples makes the next false-positive fix much easier to assess.

## Write the detection contract

For each rule, record the behavior, required telemetry, expected event fields, and the response owner. Describe the scope narrowly enough to test. “Detect suspicious traffic” is not a specification. “Alert on this synthetic request pattern in this inspected HTTP path” is.

Keep one approved matching fixture, one ordinary nonmatching fixture, and any fixture added after a false positive. Use synthetic captures or appropriately sanitized authorized data. Store hashes and provenance so later reviewers know exactly what was exercised.

## Use the engine's parser

Suricata and Snort have documented configuration tests and offline capture modes. See [Suricata's CLI reference](https://docs.suricata.io/en/suricata-7.0.8/command-line-options.html) and [Snort's traffic inspection guide](https://docs.snort.org/start/inspection). Validate the complete configuration used for the test, not just a detached rule string.

The test record should contain:

{% include terminal-figure.html key="detection-rules-regression-tests" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```text
rule_id: locally assigned identifier
engine_version: exact installed version
configuration_hash: recorded SHA-256
fixture_hash: recorded SHA-256
expected: alert present or alert absent
observed: matching identifiers and count
```

</details>

This is a schema example, not measured output. Record the actual values from the run.

## Assert the right event

Do not accept “one or more alerts” as proof. Assert the intended rule identifier and, when relevant, the source, destination, or application field. A completely unrelated signature can otherwise make a broken test look successful.

For suppression and threshold rules, define the expected count or range explicitly. Replay timing matters: an accelerated fixture may not behave like the original traffic window. Record the timing method and engine options.

**A fixture that could not fail.** CrowdStrike's [root cause analysis](https://www.crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf) of the July 19, 2024 Windows crashes is a detection-content testing story. A template type introduced with sensor 7.11 in February 2024 defined 21 input fields, while the sensor code supplied 20. The test content used a wildcard match in the 21st field, so nothing ever read that input, and the content validator also checked new instances against 21. Of the two instances released on July 19, one was the first with a specific value in that field. The interpreter read past the end of a 20-element array and the hosts crashed. That is a different product from Suricata or Snort, but the lesson transfers: a wildcard fixture shows that a rule loads, and only a fixture with a specific value in the field shows that the comparison runs.

## Separate detection from delivery

An offline fixture proves engine behavior. A live benign event proves the collection and routing path. A ticket or notification received by the intended responder proves delivery. Maintain all three where the control depends on all three.

If the product is deployed inline, add an observed client transaction result. A drop action in a file does not prove the forwarding path enforced it.

## Make exceptions testable

When narrowing a rule to fix a false positive, add that legitimate example to the fixture library before changing the rule. Rerun both the old match and the new nonmatch. An exception should identify its owner, scope, and review date rather than becoming an undocumented global bypass.

Keep fixture size modest and access controlled. Packet captures can contain credentials and personal data even when the original investigation seemed routine.

## What to release

Release the rule, its tests, configuration changes, and results together. Keep the previous working version available for rollback. The next maintainer can then see which behavior changed and rerun the cases before enabling the rules.
