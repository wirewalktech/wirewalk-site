---
layout: post
title: Validate TCP checkpoint frame boundaries before crediting delivered work
seo_title: 'HPC TCP Checkpoint Transport: Length, Digest and EOF Validation'
description: Test complete bounded messages, detect truncation and corruption, and
  separate TCP completion from accepted shard delivery on HPC service boundaries.
summary: A native bounded TCP loopback fixture verifies one complete frame and rejects
  short, corrupt, oversized and trailing-data streams.
date: "2027-01-02T01:31:56-05:00"
category: Fabric
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/hpc-tcp-checkpoint-frame-integrity-admission/
tags:
- HPC
- TCP
- Checkpoint
- Storage Networking
- Protocol
- Reliability
content_type: Technical guide
domain: High-speed networking
reference_topics:
- networking
- storage
- reliability
- benchmarking
---

A distributed workload can report all bytes submitted to a socket before its receiver has reconstructed, verified or persisted the corresponding checkpoint shard. If an application protocol treats one successful read, a graceful stream close or a positive transfer count as a complete result, a truncated or incorrectly framed message can be admitted to the next pipeline stage. The important HPC distinction is between transport progress and application-level accepted work.

This is an engineering acceptance method for a conventional TCP service that transfers bounded checkpoint segments or control records between HPC processes. It is not an RDMA datapath diagnostic or a claim about any proprietary storage protocol. The [Linux man-pages 6.20 tcp(7) documentation](https://man7.org/linux/man-pages/man7/tcp.7.html) defines TCP as a reliable, ordered, stream-oriented transport without preservation of record boundaries. The [recv(2) manual](https://man7.org/linux/man-pages/man2/recv.2.html) describes receive behavior, including the usual possibility of returning available data rather than waiting for the requested amount, and return value zero at orderly stream shutdown. [shutdown(2)](https://man7.org/linux/man-pages/man2/shutdown.2.html) documents shutting down part of a duplex connection. Python 3.12 [socket documentation](https://docs.python.org/3.12/library/socket.html#socket.socket.recv) exposes these principles through recv, sendall, settimeout and shutdown.

TCP reliable ordered transport is important, but data accepted by TCP at the receiving endpoint is not automatically the complete object the application intended. A sender saying it called sendall means the API completed, not that the peer processed an application-level record. A receiver that reads zero bytes at EOF knows no further stream bytes are forthcoming; it still needs to compare the accumulated bytes to a declared length, policy and content identity.

## Design a narrow protocol for the test

The local fixture below defines an original one-shot binary framing rule, not a replacement network protocol for existing storage products. Each connection contains exactly one record, followed by sender write-half closure. It declares a big-endian 32-bit payload length, a 32-byte binary SHA-256 digest and a bounded nonempty payload. The receiver accepts only a length between 1 and 4,096 bytes inclusive, reads exactly that many bytes, verifies the digest, and requires EOF without trailing data. The read constraint is part of this test contract and must not be added to protocols that intentionally multiplex multiple records on a retained connection.

| Field | Bytes | Receiver obligation |
| --- | ---: | --- |
| Length | 4 | Decode unsigned big-endian value; reject outside authorized bound before allocating payload |
| Digest | 32 | Read the entire value; compare with computed digest of the actual payload |
| Payload | Declared length | Read exactly the declared number of bytes; reject early EOF or operation timeout |
| End of record | EOF under this one-shot rule | Reject any subsequent byte; do not treat EOF alone as success |

This deliberately narrow scope keeps all data synthetic and all memory bounded. A real checkpoint segment protocol needs more fields, including version, generation, segment ID, offset, encoding, expected complete length, expected digest bound to the accepted producer, and a replay/retry policy. A digest transmitted alongside its payload is not authentication; an unauthorized sender could change both. Use a separately established trusted manifest or authenticated transport and authorized endpoint identity, not a self-reported digest alone. A benchmark report must distinguish a known-answer test of bytes from an adversarial security assessment, network performance qualification or durable ingest test.

Use an explicit bounded read loop. TCP does not preserve application send boundaries or packet boundaries for the reader. Calling recv with a sufficiently large requested length does not establish the message has arrived in one operation. Partial header or payload reads are normal. Conversely, multiple logical messages can arrive together if the application reads a larger stream segment. A production receiver must preserve the unconsumed bytes, cap length and concurrency, validate protocol version at the boundary and enforce a sensible overall request deadline as well as per-I/O waits. Individual socket timeouts alone can be insufficient if a stream progresses in repeated small increments over a long interval.

## Execute the native one-shot loopback fixture

The Python 3.12 script opens only a localhost TCP listener at an ephemeral port; no physical fabric, shared filesystem, remote host, service port or privileged network operation is used. Each case creates one connection and closes it. The valid synthetic payload has six bytes. To demonstrate that the receiver does not rely on a single read, the take function deliberately limits each recv request to at most three bytes. The negative cases finish the sending half of the connection with a missing byte, a modified byte, an excessive declared length, or an extra trailing byte. All inputs remain tiny. The fixture uses per-socket two-second timeouts and immediate local sending; it is not a production deadline implementation or a slow-peer test. Do not expose this toy service on a non-loopback address.

Save as frames.py. The exact code below was executed on Linux 6.18.64 with Python 3.12.16. The printed checks record actual local receiver decisions; they are not throughput, latency, retransmission or NIC measurements.

```python
import hashlib, socket, struct
MAX = 4096

def frame(body):
    return struct.pack("!I", len(body)) + hashlib.sha256(body).digest() + body

def take(s, n):
    out = bytearray()
    while len(out) < n:
        # Force small local reads; never assume recv returns a frame.
        chunk = s.recv(min(3, n-len(out)))
        if not chunk:
            raise ValueError("truncated")
        out.extend(chunk)
    return bytes(out)

def receive(s):
    size, = struct.unpack("!I", take(s, 4))
    if not 0 < size <= MAX:
        raise ValueError("length")
    digest = take(s, 32)
    data = take(s, size)
    if hashlib.sha256(data).digest() != digest:
        raise ValueError("digest")
    if s.recv(1):
        raise ValueError("trailing")
    return data

def run(wire, expect):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(2)
        with socket.create_connection(listener.getsockname(), timeout=2) as tx:
            rx, _ = listener.accept()
            with rx:
                rx.settimeout(2)
                tx.sendall(wire)
                tx.shutdown(socket.SHUT_WR)
                try:
                    result = receive(rx)
                except ValueError as e:
                    assert str(e) == expect
                    print("rejected:", e)
                else:
                    assert expect == "valid" and result == b"rank-3"
                    print("accepted: length=6 digest=match EOF=yes")

good = frame(b"rank-3")
run(good, "valid")
run(good[:-1], "truncated")
run(good[:-1] + b"4", "digest")
run(struct.pack("!I", MAX+1), "length")
run(good + b"?", "trailing")
```

```console
$ python --version
Python 3.12.16
$ PYTHONDONTWRITEBYTECODE=1 python frames.py
accepted: length=6 digest=match EOF=yes
rejected: truncated
rejected: digest
rejected: length
rejected: trailing
```

The valid frame was accepted after its payload digest and EOF were verified. Every intentional invalid frame was rejected at the appropriate contract boundary. An incomplete length header or digest would also cause the bounded read helper to fail on early EOF; those particular negative cases are not separately executed by this fixture. A reset, timeout or socket exception remains an unresolved or rejected transfer in this code, not a route to admission.

A receiver in a real service should report the outcome to the producer with the operation's immutable identity. A network acknowledgment for TCP sequence data, application acknowledgment for accepted frame contents, and checkpoint publication or commit acknowledgment are three different events. Define who acknowledges each, how a sender reconciles a missing acknowledgment and how duplicate deliveries are prevented from overwriting an already accepted generation. Idempotency belongs to that generation protocol, not to TCP stream sequence numbers.

## Translate the method to a performance or acceptance test

Do not introduce a toy framing implementation into a supported MPI or storage service. Instead, select an existing documented test endpoint that exposes comparable application-level completion and correct payload identity. If a dedicated small test service is necessary, obtain local approval for the isolated staging allocation, restrict the endpoint and source hosts, bound its message size/concurrency/wall clock, and stop it before releasing the allocation. Do not scan ports, enable new firewall rules, or inspect unrelated network flows. Pin the service build, transport configuration, OS versions, expected message format and any checksum or integrity features before the test. Record both endpoint identity and workload generation under test; avoid inferring a topology from an IP address alone.

Start with a single bounded transfer at the intended payload size; derive an independent known byte pattern and expected digest. Test intentional short record, invalid length, incorrect digest, duplicate generation, early process exit and deadline expiration using only synthetic inputs and isolated endpoint processes. Design recovery tests against the approved service implementation, not arbitrary failures on an active cluster link. Keep sender and receiver outcomes in one ledger of request IDs so a sender timeout is not treated as proof of rejection: the receiver may have already admitted the object.

For a performance cohort, report count of accepted records, accepted logical bytes, rejected records by reason, complete end-to-end wall time, configured offered work and outstanding record concurrency. Credit a segment only when the receiver has validated the expected object identity; if the procurement objective is restart-ready shards, credit only after the documented persistence and manifest gate. A successful network write may be useful for a lower-level counter, but it is not the numerator of a durable checkpoint benchmark. Keep throughput and correctness separate, including CPU load and checksum method where those affect the service. Compare at identical offered work and validation semantics. If physical fabric performance is being investigated, capture the relevant network telemetry and endpoint queue evidence separately.

Hold acceptance when a receiver erroneously admits any intentionally invalid case, loses the link between data identity and result, or fails to provide a supported completion contract. Remove the isolated endpoint when done, and preserve the accepted service configuration if the proposed change fails. The loopback fixture itself uses context managers to close all test sockets; it never changes host TCP tuning.

For deeper endpoint diagnosis, [TCP receive-queue backpressure](/writing/hpc-tcp-storage-receive-queue-backpressure/) examines the distinct question of bytes waiting for consumption, and [checkpoint copy and publish boundaries](/writing/hpc-copy-file-range-short-transfer-admission/) explains why transfer progress must be checked rather than assumed. This guide specifically concerns application-level frame completion and identity, not queue tuning or file-copy syscall progress.

Related engineering method: [Qualify UNIX control-socket identity before HPC worker handoff](/writing/hpc-unix-peer-credential-handoff-qualification/).

Related engineering method: [Qualify TCP zero-copy completion before reusing HPC checkpoint buffers](/writing/hpc-tcp-zerocopy-buffer-retirement-qualification/).
