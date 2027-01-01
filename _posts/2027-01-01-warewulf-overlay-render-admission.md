---
layout: post
title: "Qualify Warewulf overlays as per-node release artifacts"
seo_title: Warewulf 4.6 overlay rendering and HPC node admission
description: Inspect rendered Warewulf boot and runtime overlays, private file manifests, and effective per-node configuration before release.
summary: Treat rendered system and runtime overlays as configuration artifacts, not just template source code, to detect fleet-wide and node-specific provisioning drift.
date: "2027-01-01T17:40:10-05:00"
category: HPC Architecture
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/warewulf-overlay-render-admission/
tags: [Warewulf, provisioning, configuration, HPC, cluster operations]
content_type: Technical guide
domain: HPC host provisioning
reference_topics: [provisioning, os-kernel, security, networking, reliability]
---

A cluster can have a perfectly reproducible base image and still distribute the wrong network identity or scheduler configuration to a subset of nodes. The root image and the node-specific configuration are different release artifacts. Warewulf's overlay model makes this distinction explicit: it can put generated configuration over the common node root during provisioning and periodically while a node runs.

This guide addresses the v4.6.x series in the official [Warewulf overlay documentation](https://warewulf.org/docs/v4.6.x/overlays/overlays.html). It proposes a release gate based on rendered configuration and effective node state. No Warewulf controller or compute nodes were accessed for this article; the CLI inspection procedure is documented but not executed here. The local fixture tests a limited file-content and permission check on invented files.

## Establish which configuration lives at which layer

The common image should contain the approved packages, kernel and service binaries. Per-node settings may come from the Warewulf node registry, profile assignments, server configuration and templates. In v4.6.x, system overlays are applied at boot; runtime overlays are also periodically applied to a running system. This lifecycle matters as much as the file ownership. A correction to a boot-time network setting may require a reboot, while a change to a runtime file can potentially affect an active workload during the next overlay application.

Inventory the effective configuration before deciding where a setting belongs. Identify who owns each path, which service reads it, whether a changed file actually takes effect without restart, and whether the same path is represented in the base image, multiple overlays or a locally managed state mechanism. An overlay update should not, for example, reset unrelated mutable state on a node that has a separate intended lifecycle. Operating teams should agree on this before someone publishes a new network or authentication template.

The [Warewulf template reference](https://warewulf.org/docs/v4.6.x/overlays/templates.html) describes node-specific template rendering, the .ww source file naming convention, and the availability of registry metadata and some server-side content to templates. These features are useful for generating hostnames and device configurations, but mean that reviewing a template diff does not tell you the full rendered result. The same template may emit materially different settings for different nodes. Inputs also include data outside the template's source tree.

Treat rendered files as sensitive build outputs. An overlay that includes node credentials or trust material must not become a publicly visible archive. Avoid collecting full templates or generated files into unapproved logging, testing or issue-tracking infrastructure. Review the least-required path classes, use restricted private staging, and report only sanitized acceptance outcomes.

## Test the rendering explicitly before changing a controller

Start with a staging Warewulf instance that is not serving production nodes. Use a version-matched copy of synthetic node definitions, representative profiles and relevant overlays. Do not import real private keys, credentials or sensitive inventory into the fixture. Record the exact CLI and server release, base image digest, registry and profile revision, overlay source revision and intended node cohort. Have an authorized owner review the copy and the scope.

The upstream [overlay build CLI reference](https://warewulf.org/docs/v4.6.x/reference/wwctl_overlay_build.html) documents an output-directory option that writes the rendered material rather than generating the distribution image. It requires selecting the overlay. In the following documented, unexecuted inspection, use one named overlay and one named staged node at a time so their outputs remain identifiable. Substitute identifiers and configure the correct staging instance before execution.

```bash
set -eu
stage=$(mktemp -d)
chmod 700 "$stage"
wwctl overlay list --all hostname
wwctl overlay build --overlay hostname --output "$stage" test-node-a
find "$stage" -type f -printf '%P\n' | sort
```

This is a render operation against an isolated staging configuration, not a request to change the production overlay assignment. The final command reports regular file paths only, not contents. If your installation has a different overlay name, select the actual reviewed overlay from the list; the output directory should be freshly created. Restrict access to it and remove it according to approved retention rules. Do not assume output-directory mode proves final node state: it is evidence of what the selected render produced. A full candidate test still needs the system and runtime composition actually delivered for each node, and post-application checks.

Examine differences between representative renders, including node-local intended values and truly common values. Compare the target node's declared hostname, interface policy and mount destinations with inventory, not with another untrusted rendered template. Record file type, expected ownership, mode and target for links. Avoid checking content merely by finding a substring that could also appear in a comment or obsolete setting. For configuration whose parser supports a read-only validation command, validate the prospective artifact in a matching isolated userspace.

If two overlays provide the same path, establish the actual effective result with the version in service. Document and review intentional overlaps instead of assuming a particular precedence rule from an unrelated provisioning tool. The combined distribution artifacts and the node readback must agree with the approved desired state.

## Small file gate fixture

The following local Python fixture uses invented hostnames and disposable files. It illustrates checking exact normalized content and ownership-related mode, with a positive and a negative result. It is not a Warewulf renderer, parser, or directory sandbox. In a production validator, use a trusted and confined snapshot, check links and file types explicitly, and validate expected ownership from archive or installed-node metadata.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from stat import S_IMODE

def accepted(path, expected):
    return (
        not path.is_symlink()
        and path.is_file()
        and path.read_text() == expected + "\n"
        and S_IMODE(path.stat().st_mode) == 0o644
    )

with TemporaryDirectory() as tmp:
    good = Path(tmp) / "a.hostname"
    bad = Path(tmp) / "b.hostname"
    good.write_text("test-node-a\n")
    bad.write_text("test-node-a\n")
    good.chmod(0o644)
    bad.chmod(0o644)
    print("node a:", accepted(good, "test-node-a"))
    print("node b:", accepted(bad, "test-node-b"))
    good.chmod(0o666)
    print("node a, wrong mode:", accepted(good, "test-node-a"))
```

Local fixture execution:

```text
node a: True
node b: False
node a, wrong mode: False
```

The failed cases show why merely checking file presence is insufficient. They do not establish authorization, end-to-end overlay delivery or protection against concurrent modification. A real validation suite must account for directory permissions, symlink ancestry, ownership, expected ACLs or labels where relevant, and atomic handling of accepted artifacts. Define the required mode per file class; the hostname mode in the fixture is a chosen demonstration policy, not a rule for secrets.

## Validate both the boot and runtime boundary

Use drained staging nodes with console access and an independently recoverable management path. Begin with the existing accepted overlay versions on the candidate base image to isolate base-image compatibility, then introduce the candidate overlay set. Capture the selected system and runtime artifact revisions. Cold boot and check expected configuration at the point it is consumed, including actual address/interface state, root and data mounts, credentials, scheduler registration, and device availability. Check at least one independent node per profile combination for which content is expected to differ.

On a separate test, leave a node running through the runtime update cycle and compare the effective file state before and after delivery. Exercise a controlled dummy workload where appropriate to see whether a runtime file change interrupts it or is ignored until a service reload. Determine the failure signature of an unreachable controller or an interrupted download with a scoped staging scenario, and whether the node remains safe with its previous configuration. Capture stage timing against your own operating requirements rather than asserting a universal refresh or reboot duration.

Warewulf's v4.6.x documentation notes that overlay rebuild detection is not universal. A controller showing an updated source file does not prove a freshly rendered artifact was generated, nor that a particular node has received it. Confirm actual build, distribution and application as three distinct events. A private manifest of accepted artifact digests and proved node states can make this distinction auditable without retaining all generated credentials.

## Admission, exception and rollback

Block an affected cohort when expected and actual rendering differ; an unapproved path is delivered; ownership, mode or identity fails; overlay composition differs from the reviewed output; or application interrupts an active service outside its approved window. A runtime configuration change can have immediate consequences, so do not use the live fleet as the initial canary.

Keep the preceding verified registry, profiles, template sources, inputs and associated image constraints. Recover isolated canaries using that known accepted combination and confirm the previous state actually takes effect, including after cold boot and the relevant runtime-update interval. Restoring template source alone is not proof that an already distributed cache, a persistent local file or a deleted path has reverted. Reconcile all of these before returning the node to the scheduler and repeat the affected acceptance tests.

This release boundary complements [image drift validation](/writing/bcm-image-drift-release-validation/), [node-local state preservation](/writing/node-local-state-and-the-reimage-that-erases-it/) and [compute-image integrity](/writing/dm-verity-compute-image-integrity-gate/). The image digest is an essential invariant, but a coherent, correctly applied per-node configuration is its own deliverable.
