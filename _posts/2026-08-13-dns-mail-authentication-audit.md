---
title: "DNS and mail authentication: a TXT answer is not a valid policy"
category: "Enterprise IT"
tags: ["DNS", "SPF", "DKIM", "DMARC"]
summary: "Check record content, sender alignment, and real message headers before declaring mail authentication healthy."
date: "2026-08-13"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "DNS Mail Authentication: SPF, DKIM and DMARC Validation"
description: "Audit SPF, DKIM and DMARC beyond a successful TXT lookup. Check policy syntax, alignment and actual message authentication results."
---

Before trusting a mail-authentication check, inspect the returned DNS record. A wildcard or stale TXT entry can produce a nonempty answer at the wrong name. Follow the DNS inspection with an authorized message test and read the receiver's authentication results.

## Inspect the exact names

For a domain you administer, replace `example.com` and the known DKIM selector:

{% include terminal-figure.html key="dns-mail-authentication-audit" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the example as text</summary>

```bash
dig +short TXT example.com
dig +short TXT _dmarc.example.com
dig +short TXT selector1._domainkey.example.com
dig +short TXT deliberately-unused-label.example.com
```

</details>

The last query helps identify a wildcard response. An answer identical to the apex TXT content at an unrelated name deserves investigation. Confirm against authoritative nameservers and parse the actual policy rather than accepting any nonempty answer.

**Why everything here is a TXT record.** SPF once had a DNS record type of its own, type 99. [RFC 7208](https://www.rfc-editor.org/rfc/rfc7208#section-3.1) withdrew it in April 2014: the working group judged the two-type transition model flawed, saw no substantial use of type 99, and required SPF to be published as TXT only. The RFC adds that this use of TXT for structured data should not be taken "as precedent for future protocol designers." The practical result is that mail policy shares a general-purpose record type with every other string published at the name, so an answer has to be parsed before it counts. The same RFC makes two `v=spf1` records at one name a `permerror` result, not a merged policy.

## Separate the mechanisms

SPF authorizes sending infrastructure for the envelope identity. DKIM associates a cryptographic signature with a signing domain. DMARC evaluates alignment with the visible From domain and publishes handling/reporting policy. The primary specifications are [SPF, RFC 7208](https://www.rfc-editor.org/rfc/rfc7208), [DKIM, RFC 6376](https://www.rfc-editor.org/rfc/rfc6376), and [DMARC, RFC 9989](https://www.rfc-editor.org/rfc/rfc9989).

Consult current provider guidance and subsequent standards updates when implementing. This article's inspection method does not depend on copying a universal TXT record.

## Inventory legitimate senders

List the primary mail provider, billing system, CRM, website forms, and any other service sending as the domain. Record the actual envelope and signing domains from message headers. A vendor's generic setup page cannot establish which identity your account is currently using.

Remove stale authorizations through a reviewed change after confirming they are no longer needed. Do not tighten policy blindly: an overlooked legitimate sender can be rejected along with unwanted mail.

## Test with real headers

Send an approved test message from each legitimate route to a controlled mailbox. Inspect Authentication-Results, the visible From address, envelope identity, and DKIM signing domain. Confirm alignment and final delivery.

A website form displaying a thank-you message does not prove it sent mail. Verify that the receiving mailbox actually contains the message and that the sender identity is what the design intended.

## Roll policy out with evidence

Begin with an inventory and reporting workflow, review legitimate failures, and adopt stricter handling according to the organization's risk decision. Retain an explicit rollback and propagation plan. DNS caching means different receivers can observe different states during a change.

## Keep checks semantic

The automated check should validate policy syntax, uniqueness where required, record type, and the relationship between DNS and observed message authentication. It should report lookup errors as incomplete evidence, not absence or success.

Repeat after adding a SaaS sender, changing mail providers, or replacing the website's form handler. Each of those changes can add a new sender or alter the authentication path.
