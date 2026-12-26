---
title: "Encrypted traffic: decide what each security sensor can actually establish"
category: "Detection"
tags: ["TLS", "Zeek", "Suricata", "EDR"]
summary: "Combine network, endpoint, and application evidence instead of assuming one sensor sees inside every connection."
date: "2025-09-11"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "Encrypted Traffic Monitoring: Network and Endpoint Visibility"
description: "Assess what TLS network sensors, endpoints and applications can establish. Test visibility gaps and decryption tradeoffs before making detection claims."
---

Encryption leaves a network sensor with a different set of clues. Flows and handshake details may still help, while the application content remains unreadable. Plan the investigation around what each sensor can actually observe, and use endpoint or application logs for the questions it cannot answer.

## Build a visibility table

For each important service, record where encryption starts and ends, which network paths are observed, and which endpoint or application logs are available.

| Evidence source | Useful question | Important limit |
|---|---|---|
| Network flow | Which endpoints communicated? | Usually no application payload |
| TLS metadata | What handshake details were observed? | Fields vary by protocol and privacy features |
| Endpoint telemetry | Which process opened the connection? | Depends on agent coverage and trust |
| Application audit | Which authenticated operation occurred? | Depends on application logging |

Zeek's [TLS log documentation](https://docs.zeek.org/en/current/reference/logs/ssl.html) describes protocol metadata that may be available. Do not assume every connection exposes a hostname or certificate in the same way.

**Why the certificate disappeared from the wire.** TLS 1.3, published as [RFC 8446](https://www.rfc-editor.org/rfc/rfc8446) in August 2018, encrypts every handshake message after the ServerHello, and that includes the server's certificate. Zeek's [ssl.log guide](https://docs.zeek.org/logs/ssl.html) shows the effect on a passive sensor: its TLS 1.2 example carries a certificate subject, its TLS 1.3 example has a `server_name` and no certificate fields, and its ESNI/ECH examples have no `server_name` either.

### Try it on your own system

This runs both ends of a handshake in memory, with no network traffic, and searches the raw bytes each side sent for two marker names: one in the client's server-name extension, one in the server's certificate. It needs `openssl` and Python 3.7 or later, and writes two files under `/tmp`.

```bash
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj "/CN=marker-in-certificate.test" \
  -keyout /tmp/tls-k.pem -out /tmp/tls-c.pem 2>/dev/null
python3 - <<'EOF'
import ssl

def wire(version):
    s = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    s.load_cert_chain("/tmp/tls-c.pem", "/tmp/tls-k.pem")
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    c.check_hostname, c.verify_mode = False, ssl.CERT_NONE
    c.minimum_version = c.maximum_version = version
    c2s, s2c = ssl.MemoryBIO(), ssl.MemoryBIO()
    cli = c.wrap_bio(s2c, c2s, server_hostname="marker-in-sni.test")
    srv = s.wrap_bio(c2s, s2c, server_side=True)
    seen = {"client": b"", "server": b""}
    for _ in range(6):
        for side, obj, out in (("client", cli, c2s), ("server", srv, s2c)):
            try:
                obj.do_handshake()
            except ssl.SSLWantReadError:
                pass
            data = out.read()
            seen[side] += data
            out.write(data)
    return seen

for name, v in (("TLS 1.2", ssl.TLSVersion.TLSv1_2), ("TLS 1.3", ssl.TLSVersion.TLSv1_3)):
    w = wire(v)
    print(name, "| server name readable:", b"marker-in-sni.test" in w["client"],
          "| certificate name readable:", b"marker-in-certificate.test" in w["server"])
EOF
```

Output from Python 3.13 built against OpenSSL 3.5:

```text
TLS 1.2 | server name readable: True | certificate name readable: True
TLS 1.3 | server name readable: True | certificate name readable: False
```

A rule or report that keys on certificate subject or issuer has nothing to read on the TLS 1.3 connection.

## Test two observation points

Use a lab application with a known request and a unique harmless marker. Observe the client-to-service encrypted path, then inspect authorized server-side application logs. Identify which source can establish the marker and which can establish only the connection.

If there is an approved TLS termination proxy, document both sides. A sensor after termination may see plaintext traffic for that segment while missing traffic that takes a different route. The presence of a proxy does not establish universal inspection.

Suricata's [HTTP keyword documentation](https://docs.suricata.io/en/suricata-7.0.8/rules/http-keywords.html) describes application buffers used by HTTP rules. A payload rule requiring those buffers cannot be assumed to match opaque encrypted contents.

## Evaluate decryption as an architecture change

TLS inspection introduces certificate trust, private-key protection, application compatibility, and privacy obligations. Establish which traffic classes may be inspected and how the inspection infrastructure is administered. Test certificate-pinned applications and machine-to-machine clients before a rollout.

Do not make “decrypt everything” a substitute for identifying business requirements. Some flows may be better covered by endpoint detection and application audit, especially where interception changes the trust model or breaks the workload.

## Correlate without overstating certainty

Join network and endpoint records using time, addresses, ports, and host identity. Account for NAT and address reuse. A shared egress address can represent many users; it is not a user identifier.

In an analyst exercise, write each conclusion beside its evidence source. “Host A connected to service B” may be established. “User C downloaded file D” may require application audit. Keeping that distinction visible prevents a plausible story from becoming an unsupported incident finding.

## Verify the blind spots

Repeat the fixture when routing, TLS termination, or endpoint tooling changes. Retain a list of unobserved paths and assign owners. Give investigators that list before an incident, so they know where to look when the network trace cannot answer a question.
