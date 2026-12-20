# Standard library, runtime and operating system interface

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (fork of `anthropics/rattle`)
- Inventory date: 2026-12-20
- Scope: the library crates under `rattle/library` (`core`, `os`, `access`, `heap`, `global`, `alloc`, `std`, plus `arena`, `bump` and the ported code in `rattle/library/third_party`), the runtime start-up and abort paths, the Linux system call layer, FFI, and the ported third party code in `rattle/third_party`.
- Method: reading only. No compiler, prover, build or test was run. Every "proved" statement below means "the build file lists the module as proved and proof files exist"; nothing here re-checked a proof.
- Labels: VERIFIED (read in code, proof file, build file or test), DOCUMENTED UPSTREAM (stated by upstream docs, not independently checked), UNKNOWN, ABSENT (searched, not found).

STATUS: work in progress (skeleton written first; sections are filled as evidence is collected).

## Summary

(pending)

## Inventory table

| Capability | Status | Classification | Evidence | Notes |
|---|---|---|---|---|

## Details per topic

### Working notes (evidence collected so far, to be restructured)

- VERIFIED: `rattle/library` holds ten folders: `access`, `alloc`, `arena`, `bump`, `core`, `global`, `heap`, `os`, `std`, `third_party` (directory listing). The top-level README names only seven of them as library crates (`rattle/README.md:45`, `rattle/README.md:80`).
- VERIFIED: 253 files under `rattle/library` are symbolic links into `rattle/library/third_party/...` (git index mode 120000), for example `rattle/library/std/src/net/udp.rt` -> `rattle/library/third_party/rust/std/src/net/udp.rt`. Ported files carry "Modified by Anthropic" headers.
- VERIFIED: `unproved` module lists in build files: `core` 4 (`rattle/library/core/BUILD.bazel:11-16`), `alloc` 3 (`rattle/library/alloc/BUILD.bazel:11-15`), `std` 5 (`rattle/library/std/BUILD.bazel:12-18`); `os`, `access`, `heap`, `global`, `arena`, `bump` list none.
- VERIFIED: networking exists in `std::net`: `TcpListener`, `TcpStream`, `UdpSocket`, `IpAddr`, `SocketAddr`, `ToSocketAddrs`, and a `dns` module (`rattle/library/std/src/net.rt:8-29`). `UdpSocket` has `bind`, `connect`, `send`, `send_to`, `recv`, `recv_from`, `peek`, `set_nonblocking`, timeouts, TTL and multicast (`rattle/library/third_party/rust/std/src/net/udp.rt:16-268`). Every method is `#[partial] #[never_panics] #[unconfined]`.
- VERIFIED: the socket layer calls `linux::socket`, `bind`, `listen`, `accept4`, `connect`, `poll`, `shutdown`, `getsockname`, `getpeername`, `recvfrom`, `sendto` (`rattle/library/third_party/rust/std/src/net/socket.rt:75-323`), with `AF_UNIX`, `AF_INET`, `AF_INET6`, `SOCK_STREAM|SOCK_CLOEXEC`, `SOCK_DGRAM|SOCK_CLOEXEC`, `MSG_NOSIGNAL` (`socket.rt:27-39`).
- VERIFIED: `rattle/library/std/src/os/linux.rt` declares 293 `#[system_call = ".."]` functions (289 `pub fn`, 3 `pub unsafe fn`, 1 `pub(crate) fn`), including `epoll_create1`, `epoll_ctl_add/del/mod`, `epoll_wait`, `epoll_pwait`, `epoll_pwait2`, `poll`, `ppoll`, `select`, `pselect6`, `eventfd2`, `timerfd_create/settime/gettime`, `signalfd4`, `getrandom`, `clock_gettime`, `nanosleep`, `clock_nanosleep`, `socket`, `bind`, `connect`, `listen`, `accept4`, `recvfrom`, `sendto`, 28 `setsockopt_*` and 28 `getsockopt_*`.
- VERIFIED: the runtime is a Rattle crate that emits machine code with no libc: `_start`, `_overflow` (`int3`), `_panic` (`ud2`), `_map_pages`, `_unmap_pages`, `_remap_pages`, `_spawn`, `_wait`, `_wake`, plus one routine per wanted system call (`rattle/compiler/backend/runtime/src/lib.rt:158-176`). Its table of allowed calls has 301 entries (`rattle/compiler/backend/runtime/src/calls.rt:7-311`).

- VERIFIED: MIR operations (not named system calls) carry memory, threads and futexes: `map_pages`, `unmap_pages`, `remap_pages`, `spawn`, `wait`, `wake` (`rattle/compiler/lower/src/emitter/calls.rt:694-699`); the runtime implements them with `mmap`/`munmap`/`mremap`/`madvise`, `clone`, `futex`, `sched_yield` (`rattle/compiler/backend/runtime/src/linux.rt:15-43`, `pages.rt`, `thread.rt:215-266`, `futex.rt:28-96`).
- VERIFIED: the logic's list `vetted` is the allow-list (`rattle/logic/linux/calls/src/Calls.antt:30-388`) and `left_out` is the refuse-list with reasons (`Calls.antt:528-596`): `mmap`, `clone`, `futex`, `rt_sigaction` are runtime-only; `mprotect`, `mremap`, `madvise`, `shm*`, `clone3`, `fork`, `vfork`, `execve`, `wait4`, `kill`, `timer_create`, `setitimer`, `sigaltstack`, `setrlimit`, `sendmmsg`, `recvmmsg`, `seccomp`, `mount`, `unshare`, `setns`, `setuid` family are refused.
- VERIFIED: `socket` is allowed only for `AF_UNIX`, `AF_INET`, `AF_INET6` with stream (protocol 0 or TCP), datagram (protocol 0 or UDP) or, for `AF_UNIX` only, seqpacket (`rattle/logic/linux/calls/src/SystemCalls.antt:45-53`). `ioctl` has six commands (`Calls.antt:260-265`), none of them `TUNSETIFF`.
- VERIFIED: clocks are `clock_gettime` with `CLOCK_REALTIME` (0) and `CLOCK_MONOTONIC` (1) (`rattle/library/std/src/time/clock.rt:12-13,75-88`); `sleep` loops on `nanosleep` (`rattle/library/std/src/thread/sleeping.rt:25-35`).
- VERIFIED: randomness is `linux::getrandom` only; users are `RandomState` (`rattle/library/std/src/collections/hash_map/random_state.rt:31-41`) and the DNS query id (`rattle/library/std/src/net/dns/exchange.rt:95-107`). No general RNG type in `std`.
- VERIFIED: no executor in the library: `Future`, `Context`, `Poll`, `Waker`, `Wake` exist (`rattle/library/core/src/future.rt:13-38`, `rattle/library/std/src/task.rt:8-27`), `block_on` is found nowhere in `rattle/library`, `rattle/examples`, `rattle/tests`, `rattle/compiler`; tests write their own (`rattle/tests/dialect/executor/src/main.rs:4`).
- VERIFIED: panics: core's `abort_at` prints at most 1,024 bytes through the pseudo call `report` and aborts (`rattle/library/third_party/rust/core/src/panicking.rt:7-8,82-103`); the runtime's `_panic` is `ud2` and `_overflow` is `int3` (`rattle/compiler/backend/runtime/src/lib.rt:214-230`).
- VERIFIED: FFI: `extern "C"`, `extern "Rust"` and `extern "Rattle"` blocks; a foreign contract is an axiom (`rattle/compiler/backend/abi/ffi/README.md:93-103,162-172`); with foreign code libc starts the process and each thread is a pthread (`README.md:87`). `rattle/bazel/foreign.bzl` links the image with Rust's toolchain (`foreign.bzl:68-79`).
- VERIFIED: `rattle/third_party/<project>` holds license texts and, for some projects, ported files at mirrored repo paths; `sha2`, `cipher`, `crypto-common`, `primeorder`, `ppv-lite86`, `serde`, `serde_json`, `bincode`, `smoltcp`, `tokio`, `rustix`, `polling`, `mio-signals`, `hickory-resolver` hold license files only. No cipher, AEAD, curve or hash-function library was found in Rattle source.

- VERIFIED: the unproved modules are real files or inline modules: `rattle/library/alloc/src/alloc/unproved.rt`, `alloc/src/object/unproved.rt`, `alloc/src/vec/unproved.rt`, `core/src/mem/unproved.rt`, `core/src/slice/disjoint/unproved.rt`, `core/src/any/outline.rt:36` (inline), `core/src/object.rt:220` (inline), `std/src/error/unproved.rt`, `std/src/object/unproved.rt`, `std/src/rc/object/counts/unproved.rt`, `std/src/string/unproved.rt`, `std/src/sync/arc/object/counts/unproved.rt`. The `unproved` attribute is documented at `rattle/bazel/proofs.bzl:302`.
- VERIFIED: a wrapper's contract is `requires may_pass`, `ensures Made (request ..)`, `panics_only_if { ⊥ }`, plus `always io`/`ensures io` (`rattle/library/std/src/os/linux.rt:2497-2511` for `sendto`). Every wrapper is `#[partial] #[unconfined]`. The file is generated by `rattle/library/std/generate-linux.sh` from `rattle/logic/linux/signatures`.
- VERIFIED: `readv`, `writev`, `preadv*`, `pwritev*`, `recvmsg`, `sendmsg` are declared in `rattle/library/std/src/intrinsics.rt:132-223`, not in `os::linux`.
- VERIFIED: no side-channel claim: `rattle/docs/THREAT_MODEL.md:17`, `rattle/docs/THREAT_MODEL_DETAILS.md:260`, `rattle/logic/assembly/README.md:77` ("Nothing defines constant time yet").
- VERIFIED: hashing code: SipHash port `rattle/library/third_party/rust/core/src/hash/sip.rt`, wyhash-derived `rattle/library/third_party/wyhash/core/src/hash/fold.rt`, Adler-32 in `rattle/examples/zlib/format/src/adler32.rt`; MIR has `Sha256Rounds`/`Sha256Schedule` vector operations (`rattle/compiler/mir/src/rvalue.rt:149-150`) but lowering never emits them (`rattle/compiler/lower/src/emitter/vectors.rt`).

(more pending)

## Limitations and known holes relevant to this subsystem

(pending)

## Relevance to Aegis

(pending)

## Open questions (UNKNOWN items)

(pending)
