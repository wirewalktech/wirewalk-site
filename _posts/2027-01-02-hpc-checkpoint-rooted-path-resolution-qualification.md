---
layout: post
title: Qualify rooted checkpoint shard resolution before accepting a manifest
seo_title: 'HPC Checkpoint Safety: Rooted Path Resolution with Linux openat2'
description: Verify that manifest shard paths remain beneath an approved staging directory
  and reject symlinks and parent escapes before reading HPC data.
summary: An executed Linux openat2 fixture admits a regular staged shard, rejects
  an outside pathname and rejects a symbolic link without modifying shared storage.
date: "2027-01-02T01:31:56-05:00"
category: Storage
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-checkpoint-rooted-path-resolution-qualification/
tags:
- HPC
- Linux
- Checkpoint
- Storage
- Path resolution
- Acceptance
content_type: Technical guide
domain: HPC storage and recovery
reference_topics:
- storage
- os-kernel
- reliability
- benchmarking
---

A checkpoint manifest often lists paths that a compute or restart worker must resolve. If these strings are interpreted relative to a process working directory, or a staging directory is checked before a separate ordinary open, the resulting file may differ from the object the workflow expected to validate. The issue is not primarily a question of checksum speed or filesystem throughput; it is the boundary between the namespace a publisher intended to authorize and the actual object the restart process opened. A strong digest against the wrong object cannot repair that boundary.

Linux introduced openat2 in kernel 5.6. The [Linux man-pages 6.20 openat2(2) documentation](https://man7.org/linux/man-pages/man2/openat2.2.html) specifies the extensible open_how structure and resolution restrictions applied during path lookup. RESOLVE_BENEATH rejects resolution that exits the directory supplied by the directory descriptor, including absolute paths and absolute symlink targets that conflict with this rule. RESOLVE_NO_SYMLINKS separately prohibits symlink resolution throughout the path; O_NOFOLLOW alone would only affect the final component. This guide uses both restrictions, a conservative policy for regular immutable checkpoint shard files. The fixture deliberately does not claim that shared storage supports every Linux mount or server policy.

## Establish what the manifest can name

Require a relative path under a generation-specific directory that the job owns. Obtain the descriptor for that directory through a trusted parent. It should refer to the intended immutable generation and expected storage mount, not simply any object discovered under a job ID reused after a controller restart. The manifest should name the application, model or solver version, required components, expected byte lengths, endianness or payload format where applicable, and accepted content digests. The interface and the manifest serve different purposes: the interface constrains name resolution while the manifest validates content and expected members.

Do not use an untrusted absolute name as a replacement authority. A directory descriptor is not a permission bypass. Linux still applies access checks, and this method does not grant read permission to a different process or override filesystem-specific ACL semantics. The root directory must have appropriately controlled ownership and write permissions, since a named regular file can still be changed after opening. If a consumer cannot trust immutability within the root, it needs an explicit generation lease or another vendor-supported immutability contract. A valid digest at one instant does not pin that content through arbitrary writes.

| Resolution condition | Proposed policy |
| --- | --- |
| Relative name of an expected regular file | Open once under the generation descriptor; verify type, size and digest from that descriptor. |
| Path may include a parent component | Reject in manifest schema even if particular lexical normalization could stay within the root. |
| Symlink anywhere in the resolution | Reject; do not silently follow a different route. |
| A required generation spans intentionally nested mounts | Evaluate supported policy explicitly; record whether crossings are allowed before testing. |
| Missing file, permission failure or unknown filesystem support | Mark generation incomplete or unsupported; do not reinterpret as a successful admission. |

These policies are intentionally stronger than checking a path string with a prefix or normalizing it and then calling a normal open. Prefix checks can confuse similarly named directories, and independent path lookup can race with changes to the namespace. A basename schema helps but is not sufficient when members can reside in nested directories, and separate stat/read operations against a path can observe distinct objects. Open the object under the policy, use fstat on the resulting descriptor, and retain that descriptor through validation and consumption. A regular file type check should still be made; forbidding symlinks is not equivalent to requiring regular storage objects. Treat a short read, an unexpected type or missing member as a verification failure.

This example allows mount crossings inside the root. On deployments where every component must remain on the original mount, the Linux manual defines the additional RESOLVE_NO_XDEV flag; it disallows crossings including bind mounts. Some legitimate HPC staging layouts rely on those mounts, so adding it without inventory is a functional change. Record permitted storage paths first and test the intended flag combination. It is also inappropriate to interpret a rooted lookup as proof that the observed directory descriptor was obtained safely: establish that at a separately controlled boundary.

## Execute a native path-resolution fixture

This fixture requires Linux with openat2, Linux UAPI headers exposing linux/openat2.h and SYS_openat2, and a C compiler. It runs unprivileged in a private temporary directory, creates two tiny regular files and one symlink, and removes only those names when it completes. The sibling file is a synthetic outside-root target and contains no data of operational value. The file open requests nonblocking behavior to avoid hanging on a named pipe if the staging type is unexpected, but it is not a safe general method for opening arbitrary devices. Do not expose the fixture's root to untrusted writers. The expected results are a successful regular file read, EXDEV for leaving the root through a parent path, and ELOOP for the symlink. Unsupported kernel or headers must fail the test rather than fall back to unconfined open.

Save the following complete fixture as rooted-open.c. The compiler invocation keeps assertions enabled. The exact fixture was executed on Linux 6.18.64, with GCC 14.2 and a temporary tmpfs directory. It performs no physical storage measurement and no server or parallel filesystem operation.

```c
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/openat2.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

static int beneath(int dir, const char *name) {
    struct open_how how = {
        .flags = O_RDONLY | O_CLOEXEC | O_NONBLOCK,
        .resolve = RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS
    };
    return syscall(SYS_openat2, dir, name, &how, sizeof(how));
}
static void put(int dir, const char *name, const char *s) {
    int fd = openat(dir, name, O_WRONLY|O_CREAT|O_EXCL, 0600);
    assert(fd >= 0);
    assert(write(fd,s,strlen(s)) == (ssize_t)strlen(s));
    assert(close(fd)==0);
}
int main(void) {
    char base[] = "/tmp/ww-rooted-XXXXXX";
    assert(mkdtemp(base));
    int parent = open(base,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(parent >= 0);
    assert(mkdirat(parent,"stage",0700)==0);
    int d = openat(parent,"stage",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(d >= 0);
    put(parent,"outside","outside");
    put(d,"shard","approved");
    assert(symlinkat("../outside",d,"redirect")==0);

    int fd = beneath(d,"shard");
    assert(fd >= 0);
    struct stat st;
    char buf[16]={0};
    assert(fstat(fd,&st)==0 && S_ISREG(st.st_mode));
    assert(read(fd,buf,sizeof(buf))==8 && !strcmp(buf,"approved"));
    assert(close(fd)==0);
    puts("regular staged shard accepted; bytes=8");

    errno=0;
    fd=beneath(d,"../outside");
    assert(fd==-1 && errno==EXDEV);
    puts("parent-directory escape rejected: EXDEV");
    errno=0;
    fd=beneath(d,"redirect");
    assert(fd==-1 && errno==ELOOP);
    puts("symlink rejected: ELOOP");

    assert(unlinkat(d,"redirect",0)==0);
    assert(unlinkat(d,"shard",0)==0);
    assert(close(d)==0);
    assert(unlinkat(parent,"stage",AT_REMOVEDIR)==0);
    assert(unlinkat(parent,"outside",0)==0);
    assert(close(parent)==0);
    assert(rmdir(base)==0);
}
```

```console
$ uname -r
6.18.64
$ cc --version
cc (Debian 14.2.0-19) 14.2.0
$ cc -std=c11 -Wall -Wextra -Werror -O2 rooted-open.c -o rooted-open
$ ./rooted-open
regular staged shard accepted; bytes=8
parent-directory escape rejected: EXDEV
symlink rejected: ELOOP
```

A successful test establishes the restriction and byte identity for three local cases—not a proof of behavior on an arbitrary target cluster. It does not validate a concurrent malicious namespace, an NFS or Lustre server failover, hard-link provenance, filesystem permissions, mount topology, object mutation after opening, kernel vulnerability status or crash recovery. Hardlinks in the admitted directory may still identify the same inode as another pathname; path-resolution restrictions cannot determine the origin of that inode. Establish ownership, inventory permitted entries and disallow unexpected hardlinks where the application contract requires distinct objects. Inode and link observations are context rather than universal identity tokens across independent storage authorities.

## Apply the gate to an actual cluster image

Proposed read-only preflight (not run against a cluster):

```sh
uname -r
findmnt -T "$APPROVED_STAGE" -o TARGET,SOURCE,FSTYPE,OPTIONS
stat -Lc '%F %a %u:%g' "$APPROVED_STAGE"
```

Set APPROVED_STAGE only to a reviewed existing disposable staging location. Do not include private hostnames or mount configuration in a public test report. Compare the exact system image, C library/syscall support, kernel policy and client/server filesystem versions against the vendor's supported configuration. Kernel availability alone is not enough in a container or scheduler job: a syscall filter may deny openat2, and the mount namespace and path view may differ from an administrative shell. Use the same execution context as the intended consumer without broadening its privileges to make a test pass.

Convert the local fixture to create its uniquely named temporary directory inside the authorized staging mount instead of /tmp. Use a controlled parent with the test worker's normal permissions, a modest quota and explicit cleanup; do not point any negative case at real files. Run single-node first. Then, if the workflow allows cross-node recovery, arrange an immutable synthetic generation published by an approved writer and validate it in separate approved consumers; repeat with another permitted generation under controlled rollout. The path for each consumer must be selected from the validated manifest, and content checks should use the descriptor it actually opened. A file missing on one client while visible on another is a readiness failure or an unresolved consistency observation, not a reason to disable the restriction. Do not invoke the production restart controller or modify cluster-wide mount settings.

For each image, the report needs the generation ID, expected root identity, supported flag policy, actual namespace view, test case and observed errno, byte/digest checks and a clear statement of whether the tested filesystem was local or remote. If the filesystem rejects a flag, classify it as unsupported or unknown until authoritative documentation or a separately controlled test establishes why. EAGAIN from the resolution operation can mean the kernel could not safely ensure the path constraint during a race; any retry must preserve the exact constraints and stay bounded. Do not transform the path into a broader request to obtain a success.

A release gate requires all designed positive cases to be admitted and negative cases to fail before the result is considered usable. Also verify the real solver can restore its approved synthetic dataset by the chosen admission path and obtains the expected scientific answer or documented checksum invariant. If enabling the new path policy blocks legitimate jobs, retain the old supported application version while the owner evaluates the policy and access layout. Do not automatically fall back to a less restrictive read within the same failed generation. The local test modifies no operational files and leaves no successful temporary fixture data; on assertion failure, inspect and remove only the private fixture directory after verifying its identity.

For publication identity rather than pathname resolution, compare [single-winner checkpoint publication](/writing/hpc-checkpoint-noreplace-publication-race/) and [atomic manifest exchange](/writing/hpc-checkpoint-atomic-exchange-generation-qualification/). These operations address committing a generation name; they do not establish what an independently supplied manifest is permitted to resolve.
