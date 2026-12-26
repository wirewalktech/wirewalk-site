---
layout: post
title: "Diagnose DNS failures without mistaking resolver errors for service outages"
seo_title: "DNS Troubleshooting: Linux NSS, dig, DoH and HTTPS Endpoint Tests"
description: "A read-only enterprise DNS troubleshooting runbook that separates Linux client resolution, recursive and authoritative DNS, TLS, HTTP redirects and actual service availability."
summary: "Find the failed layer before changing DNS: compare the application resolver, authoritative delegation and a known endpoint, with a downloadable offline DNS-answer comparator."
date: "2026-12-25T08:04:00-05:00"
category: "Enterprise IT"
author: "Wirewalk Engineering"
author_url: /writing/
permalink: /writing/diagnose-dns-resolver-versus-service-failure/
tags: [DNS, Linux, Networking, SRE, TLS, HTTP]
series: "Enterprise infrastructure and security"
content_type: Technical runbook
domain: Networking and systems administration
---

When a web portal, package mirror, API, cluster login node or object-storage endpoint stops working, the first report is often "DNS is down." A failed lookup can instead mean that a diagnostic tool is missing, the executing namespace cannot reach its configured resolver, a VPN is selecting a different DNS view, or a proxy is resolving on the client's behalf. DNS may be healthy while the transport, certificate, redirect or application is broken.

Do not replace resolvers or change a zone to make a single probe turn green. Separate the layers and preserve the evidence that tells you which one failed. This procedure uses read-only commands on an approved diagnostic host, no production configuration changes and no authenticated requests or form submissions. Substitute names and addresses of services you are permitted to test; the placeholder `example.test` names and documentation addresses below are intentionally not live services. The command patterns are documented and the offline comparator has been executed against controlled fixtures; no live cluster or customer service was examined for this article.

**When "DNS is down" was the symptom.** On October 4, 2021, public resolvers including 1.1.1.1 and 8.8.8.8 began returning SERVFAIL for facebook.com, and [Cloudflare's account](https://blog.cloudflare.com/october-2021-facebook-outage) describes resolvers worldwide handling 30 times their usual query load as clients retried. From outside, it looked like a DNS failure. [Facebook's own write-up](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/) puts the cause elsewhere: a command issued during routine backbone maintenance took down every backbone connection, and a bug in the audit tool meant to block such a command let it through. The authoritative DNS servers are built to withdraw their BGP advertisements when they cannot reach the data centers, so they did, and "became unreachable even though they were still operational." Every DNS probe failed. The fault was in the backbone.

## 1. Identify what actually failed

| Observation | Evidence it establishes | What it does not establish |
| --- | --- | --- |
| Application reports a lookup error | That application's resolution attempt did not produce a usable result | The public DNS zone is missing |
| Local NSS lookup fails | This host's configured name-service path failed to return a usable address | The authoritative server has no record |
| Recursive DNS returns NXDOMAIN | This resolver reports a name error for the lookup, possibly the terminal CNAME target | Every resolver sees the same result |
| DNS returns an address | This resolver returned a usable address for the requested type | TCP, TLS or application health |
| HTTPS probe returns a redirect | An HTTP-speaking endpoint returned a redirect | The final destination works |
| TLS and HTTP work for one address | That request succeeded along the path used | Every DNS address, region or user path is healthy |

Start with an incident record: exact wall-clock UTC time, fully qualified host name, port, application and version, error string, address family and network context (VPN, proxy, namespace, resolver). Record the expected result: perhaps a particular CNAME, a managed endpoint, a documented redirect, or an authenticated service accessible only through an internal network. Use only approved sample names and omit tokens, cookies, internal topology and confidential resolver addresses from an externally shared report.

<figure class="lab-figure"><img src="/assets/diagrams/diagnose-dns-resolver-versus-service-failure.svg" alt="Six read-only probes listed from the host name-service path down to a named HTTPS request pinned to one address, with the section that covers each." width="960" height="520" loading="lazy" decoding="async"><figcaption><strong>Which probe tests what.</strong> Work down the rows and stop at the first one that fails; the accent line marks where a correct address stops being evidence about the service.</figcaption></figure>

## 2. Check the application name-service path

For a Linux system using glibc use the [getent manual's ahosts database](https://www.man7.org/linux/man-pages/man1/getent.1.html). It invokes the name-service lookup path through `getaddrinfo()`, not a raw DNS packet query. A host can therefore resolve through a local hosts file or another Name Service Switch source even when DNS itself is unavailable.

The following set checks for installed tools, captures the system resolver's configured context and preserves the lookup exit status. Run it from the same network context as the affected service, where permitted. A debug container or login shell can have different DNS settings than the application; in that situation this is only a comparison point.

```bash
host='service.example.test'  # replace with the approved host
fqdn="$host."
date -u '+%Y-%m-%dT%H:%M:%SZ'
for tool in getent dig resolvectl curl; do
    command -v "$tool" || printf '%s unavailable\n' "$tool"
done
grep '^hosts:' /etc/nsswitch.conf
ls -l /etc/resolv.conf
cat /etc/resolv.conf
if command -v getent >/dev/null 2>&1; then
    if getent ahosts "$host"; then
        printf 'getent exit=0\n'
    else
        rc=$?
        printf 'getent exit=%s\n' "$rc"
    fi
fi
```

Retain errors as errors: a missing executable, network policy refusal or timeout is **not** an empty DNS record. `getent ahosts` can print several rows for one address due to different socket types. The returned address families can depend on local network configuration and the application's address-selection behavior; do not use this command alone to declare an AAAA record absent.

### Try it on your own system

`localhost` is a quick way to see that the name-service path and DNS are separate sources. The `-s` option of `getent` overrides `nsswitch.conf` for one lookup, so the same name can be asked of the hosts file and of DNS alone:

```console
$ grep '^hosts:' /etc/nsswitch.conf
hosts:          files dns
$ getent -s files ahosts localhost; echo "exit=$?"
127.0.0.1       STREAM localhost
127.0.0.1       DGRAM  
127.0.0.1       RAW    
exit=0
$ getent -s dns ahosts localhost; echo "exit=$?"
exit=2
```

This ran in an editorial workspace on glibc 2.39. Its recursive resolver returned NXDOMAIN for `localhost`, so DNS alone failed with exit 2 while the hosts file answered. Some resolvers answer `localhost` themselves, so your last command may return an address. Either way, with `files` listed first, an application calling `getaddrinfo()` gets the hosts-file answer and never asks DNS.

On a system using systemd-resolved, a per-link route-only DNS domain can steer a name to different upstream servers than the default path. In [systemd 257's resolvectl documentation](https://www.freedesktop.org/software/systemd/man/257/resolvectl.html), `status` reports resolver state and `query` issues a resolution request. Check that the daemon and client are present and use only read operations:

```bash
if command -v resolvectl >/dev/null 2>&1; then
    resolvectl status
    resolvectl query "$fqdn"
fi
```

For non-systemd or musl-based containers, inspect the application's resolver and network configuration instead; `resolvectl` is not universally applicable. Do not restart the resolver, flush caches or replace `/etc/resolv.conf` during evidence collection.

## 3. Compare recursive DNS, then the delegation path

The [BIND 9.20.19 dig reference](https://bind9.readthedocs.io/en/v9.20.19/manpages.html) documents recursion controls, timeouts and delegation tracing. The following uses an explicit qualified name (trailing dot), so a search suffix is not silently added to the packet's question. Record the full header and answer/authority sections; an abbreviated address-only result loses the distinctions you need.

```bash
dig -v
dig "$fqdn" A +time=2 +tries=1
dig "$fqdn" AAAA +time=2 +tries=1
dig "$fqdn" CNAME +time=2 +tries=1
```

These queries normally use the resolver(s) available to dig. Its configuration and DNS path need not match the application's name-service path. A response marked NXDOMAIN (RCODE 3) differs from SERVFAIL (2) or REFUSED (5); NOERROR (0) without an address may be a negative answer for the requested record type, a CNAME-only result, or an incomplete view. Review the question, authority section and alias chain. [RFC 2308](https://www.rfc-editor.org/rfc/rfc2308) specifies DNS negative caching. Lowering a zone's TTL during an incident does not invalidate entries already cached with the earlier TTL; previously cached negative answers may persist too.

Compare against explicit **approved** recursive resolver addresses. For a public name, when an investigation requires examining the public delegation path, use a diagnosis host allowed to reach the relevant authoritative servers via UDP/TCP port 53. Do not run iterative public tracing for internal names or from networks where direct DNS is prohibited.

```bash
# Replace the documentation address with the approved resolver.
rec='192.0.2.53'
dig @"$rec" "$fqdn" A +time=3 +tries=1
dig @"$rec" "$fqdn" AAAA +time=3 +tries=1
# Public delegation troubleshooting only, when approved:
dig +trace "$fqdn" A
```

From the trace or the authoritative zone's documented delegation, identify the actual authoritative servers for the queried name. Query those servers without requesting recursion. A reply with the authoritative answer (AA) flag and the intended RRset provides evidence about that server's view of that zone; a referral or a response from a non-authoritative intermediary does not. If the response includes a CNAME into a different zone, follow that zone's authority separately rather than expecting the first server to have its ultimate address.

```bash
# Replace with the discovered, approved authoritative server IP.
auth='192.0.2.54'
dig @"$auth" "$fqdn" A +norecurse +time=3 +tries=1
dig @"$auth" "$fqdn" AAAA +norecurse +time=3 +tries=1
dig @"$auth" "$fqdn" A +norecurse +tcp +time=3 +tries=1
```

The TCP probe helps distinguish some transport constraints from record errors; it is not a substitute for DNSSEC validation. If delegation appears inconsistent, inspect the parent NS/DS and child NS/DNSKEY on their respective authorities and compare SOA serials between authorities where applicable. Do not change DS, remove DNSSEC or set a client's checking-disabled flag just to suppress SERVFAIL. The authentication data (AD) bit describes validation reported by the responding resolver according to [RFC 4035](https://www.rfc-editor.org/rfc/rfc4035); an unset AD flag alone is not a DNSSEC failure or proof that an answer is false.

## 4. Get a public recursive view when dig is missing

For a public hostname only, if policy allows external recursive resolution, a DNS-over-HTTPS endpoint provides a useful independent vantage when the diagnostic client's UDP/TCP DNS is constrained. This does **not** repair the application's resolver, establish the client's cache state, or query a specific authoritative server directly. Google Public DNS offers a [documented JSON GET API](https://developers.google.com/speed/public-dns/docs/doh/json) separate from the [RFC 8484](https://www.rfc-editor.org/rfc/rfc8484) DNS wire-format HTTPS interface.

Avoid sending internal hostnames, search suffixes or private-zone data to a public resolver. Public DNS providers receive the query name; an empty client-subnet hint does not make the requester anonymous. Never switch system DNS settings for this diagnostic. The example captures the public DNS result locally with HTTPS verification enabled and no redirect following. Confirm the hostname is publicly approved first.

```bash
# PUBLIC name only. Replace this reserved placeholder.
public_name='service.example.test.'
umask 077
curl -q --silent --show-error --fail --get --max-time 15 \
  --data-urlencode "name=$public_name" \
  --data-urlencode 'type=A' \
  --data-urlencode 'edns_client_subnet=0.0.0.0/0' \
  'https://dns.google/resolve' > public-a.json
```

If curl fails, retain the exit status and do not interpret an empty or partial file as DNS. For a successful transfer, examine DNS `Status`, `Question`, `TC`, `AD`, `Answer` and `Authority` in the returned object. HTTP 200 means that the DoH transport returned an HTTP success; it may carry a DNS error response. Query AAAA in a separate capture if the workload uses IPv6. Do not compare an A result from one resolver to an AAAA result from another.

A public resolver may intentionally return a different IP set due to geolocation, anycast, provider routing or cache age. A private-zone view may intentionally differ from a public one. Agreement does not establish the authoritative record or endpoint health; disagreement is the start of a narrower investigation.

## 5. Compare cached DNS evidence offline

Download [dns-view-compare.py](/assets/lab-tools/dns-view-compare.py), [left fixture](/assets/lab-tools/dns-view-left.json), [right fixture](/assets/lab-tools/dns-view-right.json) and [offline tests](/assets/lab-tools/test-dns-view-compare.py). The script accepts two saved JSON responses in the documented Google DoH shape. Capture each view separately with its query time and resolver identity, then compare locally. It never performs network requests.

The utility requires the same A or AAAA question for both inputs, follows the CNAME chain even if the response records arrive out of order, normalizes the reachable address set, and ignores unrelated address records. It reports TTL ranges and authentication flags without using their equality as a pass criterion. A truncated response, contradictory aliases, a CNAME loop or malformed input is rejected. Its deliberately small scope is ASCII host names (use A-labels for internationalized names), one DNS question, and A/AAAA/CNAME records in the Answer section; it does not implement DNSSEC, negative-cache TTL analysis, zone transfers or a full recursive resolver.

The fixtures are **synthetic**: their `.test` names and documentation addresses are reserved by [RFC 2606](https://www.rfc-editor.org/rfc/rfc2606) and [RFC 5737](https://www.rfc-editor.org/rfc/rfc5737). They model two captures with the same address set but different answer order and TTL. This is actual execution in a local Python 3.12.16 environment, not a live resolver measurement:

```console
$ python dns-view-compare.py dns-view-left.json dns-view-right.json; echo "exit=$?"
left: Status=0 AD=false
  chain: service.example.test. -> edge.example.test.
  addresses: 192.0.2.10, 192.0.2.11
  answer TTL range: 60..120 s
right: Status=0 AD=false
  chain: service.example.test. -> edge.example.test.
  addresses: 192.0.2.10, 192.0.2.11
  answer TTL range: 42..90 s
Same alias path and address set observed; no service-health conclusion.
exit=0
```

| Exit | Interpretation |
| --- | --- |
| 0 | Same usable address set and same alias path observed in both captures |
| 1 | Two usable views differ or only one contains a usable address |
| 2 | Input error, unsupported or truncated response, different question, or conflicting chain |
| 3 | Neither view includes a usable terminal address; inspect each status and authority evidence |

The accompanying test suite was executed locally with 13 passing cases: record ordering and TTL differences, changed addresses, NXDOMAIN, SERVFAIL, mismatched names, truncation, malformed status, unrelated records, alias conflicts and loops, AAAA normalization, wrong address family, and a missing terminal address. Reproduce locally with:

```bash
python test-dns-view-compare.py
```

Neither the fixture result nor the program's exit status is an uptime test.

## 6. Separate transport, certificate and HTTP redirect behavior

Once there is a known endpoint, verify the requested service itself. A direct TCP probe can establish connection reachability, not certificate validity or application health. An HTTPS request with the correct URL host preserves virtual-host routing, TLS server-name indication and hostname verification. Never test by changing the URL to a naked IP and disabling TLS verification: a generic default virtual host could answer while the real named service is broken.

These curl probes use the [documented options and write-out variables](https://curl.se/docs/manpage.html). Use curl 8.7.0 or newer for `proxy_used` and record the installed version. `-q` as the first argument omits default curl configuration; review required organizational proxy and CA settings explicitly rather than disabling them. Use a public, unauthenticated read-only route and do not include credentials. HEAD avoids downloading a response body but some endpoints reject HEAD; a HEAD refusal does not establish an application outage. Follow with a documented read-only health path using GET if necessary and approved.

```bash
curl --version
fmt='HTTP=%{response_code} proxy=%{proxy_used} remote=%{remote_ip} connect=%{time_connect} TLS=%{ssl_verify_result} redirect=%{redirect_url}\n'
curl -q --head --silent --show-error --max-time 15 \
  --output /dev/null --write-out "$fmt" "https://$host/"
rc=$?
printf 'curl exit=%s\n' "$rc"
```

If direct access is already permitted and expected for this diagnostic host, a **single-request** hostname-to-address override using [curl's --resolve option](https://everything.curl.dev/usingcurl/connections/name.html) can isolate the DNS lookup from the actual endpoint. It keeps the URL host and correct certificate verification. Substitute a known, authorized address belonging to the service. Do not bypass an organization's required egress proxy or connect directly to an origin protected by a CDN. If the route legitimately uses a proxy, the proxy may resolve the target itself and the remote IP may be the proxy; do not treat that path as a pinned endpoint test.

```bash
ip='192.0.2.10'  # approved address learned from your service inventory
curl -q --head --silent --show-error --max-time 15 \
  --resolve "$host:443:$ip" \
  --output /dev/null --write-out "$fmt" "https://$host/"
rc=$?
printf 'curl exit=%s\n' "$rc"
```

Confirm `proxy=0` and `remote` matches the approved address before interpreting the override as a direct connection. A curl exit of zero with a 403 or 500 is an HTTP response, not a service-health pass; zero is transport-level transfer success unless additional error options are requested. A certificate verification result is meaningful only if a relevant TLS handshake was actually reached. If the HTTP response is 301/302/307/308, inspect the destination before following. The redirect could be an intended HTTPS upgrade or a different host that requires its own DNS, TLS and authentication checks. Avoid following untrusted destinations or sharing query strings in incident reports.

A named request that fails while a direct, certificate-valid pinned request succeeds on the same network is stronger evidence for a resolver or address-selection problem, but not absolute proof. Repeat against each expected service address and family within authorized probe limits; a single transient or stale endpoint can create a misleading comparison.

## 7. Close the incident without masking the cause

| Observed discrepancy | Next investigation |
| --- | --- |
| App lookup fails; same network's raw recursive lookup works | NSS sources, container namespace, VPN routing, application cache and resolver library |
| Recursive answer differs from intended authoritative record | Cached positive/negative TTL, delegation, per-resolver policy, DNSSEC and split view |
| Public DoH works; internal recursive lookup fails | Internal resolver connectivity and zone routing; preserve private DNS behavior |
| Correct address; connection timeout or refusal | Approved route, firewall policy, address family, listener and proxy |
| Connection succeeds; certificate validation fails | Named endpoint identity, trust chain and expiry; never turn off verification |
| Named TLS succeeds; wrong HTTP status or redirect | Reverse-proxy routing, application deployment, health path and authentication |

A zone or resolver fix may be appropriate **after** the failed layer is demonstrated. Have the responsible service owner approve the change, record current DNS values, preserve a reversible configuration, bound the scope and re-run the same observations after propagation. For DNS changes, rollback restores the former authoritative state but cannot instantly overwrite resolver caches. Define an acceptance window across intended client paths, address families and resolver views, not a single successful public probe. Retain the original negative and positive observations: the incident is closed when the affected service path works as intended, not merely when a different diagnostic vantage returns an address.

Related Wirewalk guides: [DNS and mail authentication](/writing/dns-mail-authentication-audit/) for TXT policy checks, and [Linux service memory pressure](/writing/linux-cgroup-memory-pressure-triage/) when name resolution and transport succeed but application latency persists.
