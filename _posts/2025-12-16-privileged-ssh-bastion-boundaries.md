---
title: "Privileged SSH: make the bastion a real boundary"
category: "Identity"
tags: ["OpenSSH", "Bastion", "Privileged access"]
summary: "A jump host is useful only when direct access, forwarding, and downstream authority are deliberately controlled."
date: "2025-12-16"
last_reviewed: "2026-09-09"
series: "Enterprise infrastructure and security"
seo_title: "OpenSSH Bastion Security: Access and Forwarding Boundaries"
description: "Check OpenSSH bastion controls for direct access, forwarding and downstream privilege. Test effective settings while preserving a recovery route."
---

After installing a bastion, try the old direct SSH route. If it still works from the same broad networks, administrators can bypass the new hop and its logging. Enforce the intended route on the managed hosts and the network, then test both routes.

## Define the authorized route

Document which administrator devices can reach the bastion, which hosts it can reach, and which identities are accepted downstream. Separate ordinary user access from privileged maintenance. Keep a tested emergency route for recovery, with explicit ownership and audit.

The boundary includes network policy and host authentication. Neither one substitutes for the other.

<figure class="lab-figure"><img src="/assets/diagrams/privileged-ssh-bastion-boundaries.svg" alt="Four access cases around an SSH bastion: an approved administrator through the bastion is allowed, an unrelated user through the bastion is denied, direct SSH from an ordinary client network is refused, and an emergency console route still works." width="960" height="520" loading="lazy" decoding="async"><figcaption><strong>Four routes to test.</strong> Follow each numbered route from left to right; the accented one is the old direct path that has to fail for the bastion to mean anything.</figcaption></figure>

## Inspect effective OpenSSH settings

OpenSSH documents configuration processing, `Match` rules, forwarding controls, and authorized principals in [sshd_config](https://man.openbsd.org/sshd_config). On a Linux lab server with an installed OpenSSH daemon:

{% include terminal-figure.html key="privileged-ssh-bastion-boundaries" %}

<details class="terminal-source" markdown="1">
<summary>Read and copy the original commands</summary>

```bash
sudo sshd -t
sudo sshd -T
```

</details>

The first checks configuration validity; the second displays effective settings for the default context. Where `Match` blocks are used, test the intended connection context with the version-supported `-C` options as well. Keep the output restricted because it reveals security configuration.

Do not assume that the last line in a configuration file overrides earlier values. Includes and first-obtained-value behavior make visual inspection alone unreliable.

## Test the access matrix

Use a pilot host and test four cases: approved administrator via bastion, unrelated user via bastion, direct connection from an ordinary client network, and the emergency path. Define the expected result for each.

Test both authentication and privilege elevation. An account that can log in but cannot perform the approved task is an operational failure; an account that can become root everywhere may be broader than intended.

If certificates are used, test expired and unauthorized principals with disposable credentials. Certificate issuance policy and signer protection become part of the access boundary.

## Review forwarding and sessions

Agent, TCP, and other forwarding features can extend authority beyond the apparent login route. Disable unnecessary features using the supported controls and test the workflows that remain. OpenSSH also notes that forwarding restrictions are not complete confinement for a user who can execute arbitrary code on the host.

**How one forwarded agent became root on other hosts.** The [Matrix.org post-mortem for its April 2019 breach](https://matrix.org/blog/2019/05/08/post-mortem-and-remediations-for-apr-11-security-incident/) shows what forwarding does to a route. An attacker got into a public Jenkins server through CVE-2019-1003000 on March 13, reached a build machine from it, and left a trap there. On April 4 an engineer logged in to that machine over SSH with agent forwarding on, and the trap used the forwarded agent to add the attacker's key to root on other hosts. Forensics later found the same unrecognized key on 19 hosts. Several ops staff had `ForwardAgent yes` set for the whole domain. Matrix.org's fix was to disable agent forwarding on its servers and use `ssh -J` (ProxyJump) instead.

Record session start, identity, destination, and privileged actions according to the organization's logging policy. Do not promise full command attribution merely because SSH authentication logs exist.

### Try it on your own system

On the bastion, list the forwarding settings that are actually in effect. On an administrator workstation, print the client settings that would apply to the bastion; `ssh -G` evaluates the configuration and exits without connecting. Replace the host name with your own.

```bash
sudo sshd -T | grep -Ei 'allowagentforwarding|allowtcpforwarding|permittunnel|gatewayports'
ssh -G bastion.example.com | grep -Ei 'forwardagent|proxyjump'
```

Look for a `forwardagent yes` or an `allowagentforwarding yes` that nobody can name a workflow for.

## Roll out without losing recovery

Keep a working rescue session and independently verified console access during the pilot. Apply changes to a small group, establish a new session through the intended route, and verify both allowed and denied behavior before expanding.

Check the route again from a fresh session before closing the rescue connection. Confirm that downstream privileges and emergency access still behave as intended. See [management-network isolation](/writing/management-network-bmc-isolation/) for the infrastructure beneath that route.
