# Standard library, runtime and operating system interface

- Baseline commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` (fork of `anthropics/rattle`)
- Inventory date: 2026-12-20
- Scope: the library crates under `rattle/library` (`core`, `os`, `access`, `heap`, `global`, `alloc`, `std`, `arena`, `bump`, and the ported code in `rattle/library/third_party`), the runtime start-up and abort paths (`rattle/compiler/backend/runtime`), the Linux system call layer (`rattle/library/std/src/os/linux.rt`, `rattle/logic/linux/calls`), FFI (`rattle/compiler/backend/abi/ffi`, `rattle/bazel/foreign.bzl`), and the ported third party code in `rattle/third_party`.
- Method: reading only. No compiler, prover, build, test or benchmark was run. In this file "listed as proved" means: the crate's build file does not list the module under `unproved`, and proof or spec files exist in the tree. No proof was re-checked.
- Labels: VERIFIED (read in code, proof statement, build file, script or test), DOCUMENTED UPSTREAM (stated by upstream docs, not independently checked), UNKNOWN (could not determine), ABSENT (searched and not found; the search is stated).

## Summary

1. VERIFIED: `rattle/library` holds nine crates (`core`, `os`, `access`, `heap`, `global`, `alloc`, `std`, `arena`, `bump`) plus `third_party`. Build files list 12 modules as unproved: 4 in `core`, 3 in `alloc`, 5 in `std` (`rattle/library/core/BUILD.bazel:11-16`, `rattle/library/alloc/BUILD.bazel:11-15`, `rattle/library/std/BUILD.bazel:12-18`). The other six crates list none.
2. VERIFIED: the runtime is freestanding x86-64 Linux with no libc. It is a Rattle crate that emits machine code for `_start`, page mapping, thread spawn, futex wait and wake, and one short routine per system call (`rattle/compiler/backend/runtime/src/lib.rt:4-8,158-176`).
3. VERIFIED: a panic aborts the process (`ud2`), a stack overflow is `int3`, and there is no unwinding (`rattle/compiler/backend/runtime/src/lib.rt:214-230`, `rattle/library/std/README.md:97`).
4. VERIFIED: the system call surface is a closed allow-list of 301 names. The logic's `vetted` list, the runtime's table and the library wrappers agree name by name: 293 wrappers in `os::linux` plus 8 vectored and message calls declared in `rattle/library/std/src/intrinsics.rt`. A second list, `left_out`, refuses calls with a stated reason (`rattle/logic/linux/calls/src/Calls.antt:28-388,531-596`).
5. VERIFIED: a system call wrapper's contract says only which call was made and with which arguments. It does not say what the kernel did. Every wrapper is `#[partial] #[unconfined]` (`rattle/library/std/src/os/linux.rt:2497-2518`).
6. VERIFIED: networking exists as blocking BSD sockets: `TcpListener`, `TcpStream`, `UdpSocket`, Unix stream, listener and datagram sockets, address types, and a DNS stub resolver. All socket methods are `#[partial] #[never_panics] #[unconfined]` and carry no functional contract beyond a byte-count bound on stream reads and writes (`rattle/library/third_party/rust/std/src/net/socket.rt:72-323`).
7. VERIFIED: only `AF_UNIX`, `AF_INET` and `AF_INET6` stream and datagram sockets pass the logic's test. Raw, packet and netlink sockets, `io_uring`, `sendmmsg`, `recvmmsg`, `mmap` from user code, and any TUN or TAP `ioctl` are not available (`rattle/logic/linux/calls/src/SystemCalls.antt:43-53`, `rattle/logic/linux/calls/src/Calls.antt:284-289,568-569`).
8. VERIFIED: readiness and timer primitives exist only as raw calls (`epoll_*`, `poll`, `ppoll`, `select`, `pselect6`, `eventfd2`, `timerfd_*`, `signalfd4`). The library has no event loop, no executor, no reactor and no timer wheel. `Future`, `Context`, `Waker` and `async` exist in the language and `core`.
9. VERIFIED: there is no cryptography in the library. The hashing code found is SipHash-1-3, a wyhash-derived fold hasher and Adler-32. Randomness is the `getrandom` call only. Upstream states that nothing is claimed about timing or side channels (`rattle/docs/THREAT_MODEL.md:17`, `rattle/logic/assembly/README.md:77`).
10. VERIFIED: FFI to C and Rust exists, but each foreign contract is an axiom, libc then starts the process, and a verdict covers such a program only down to MIR (`rattle/compiler/backend/abi/ffi/README.md`, `rattle/docs/THREAT_MODEL.md:43-45`).

## Inventory table

| Capability | Status | Classification | Evidence | Notes |
|---|---|---|---|---|
| Library crate list | exists | VERIFIED | directory listing of `rattle/library`; `rattle/README.md:45-47` | README names seven crates for `--library-crates`; `arena` and `bump` are extra allocators |
| Unproved module list | exists | VERIFIED | `rattle/library/core/BUILD.bazel:11-16`, `rattle/library/alloc/BUILD.bazel:11-15`, `rattle/library/std/BUILD.bazel:12-18`, `rattle/bazel/proofs.bzl:302` | 12 modules; a program that reaches one gets no verdict |
| Collections (`Vec`, `VecDeque`, `LinkedList`, `BinaryHeap`, `BTreeMap`, `BTreeSet`, `HashMap`, `HashSet`) | exists | VERIFIED | `rattle/library/std/src/collections/`, `rattle/library/alloc/src/vec/` | functional contracts are partial (`rattle/library/std/README.md:44-50`) |
| Strings and text | exists | VERIFIED | `rattle/library/core/src/str/`, `rattle/library/std/src/string/` | `string-unproved` module; Unicode case beyond ASCII promises only to return (`rattle/library/std/README.md:34`) |
| Formatting (`format!`, `write!`, `Display`, `Debug`) | partial | VERIFIED | `rattle/library/std/src/fmt/`, `rattle/library/std/README.md:24,86-92` | a `fmt` writes only to a `String`; holes with options have no contract |
| Error types (`io::Error`, `error::Error`) | partial | VERIFIED | `rattle/library/third_party/rust/std/src/io/error.rt:22`, `rattle/library/third_party/rust/std/src/error.rt:27`, `rattle/library/std/README.md:78,108` | `dyn Error` downcast is in `error-unproved`; `io::Error::new` keeps only text |
| Global allocator (`heap`) | exists | VERIFIED | `rattle/library/heap/README.md`, `rattle/library/heap/BUILD.bazel` | per-thread heaps, ported in part from mimalloc; no proof bounds memory or time |
| Other allocators (`arena`, `bump`), `Allocator` trait, fallible `try_` methods | exists | VERIFIED | `rattle/library/arena/README.md`, `rattle/library/bump/README.md`, `rattle/library/alloc/README.md` | `try_` methods return `Err` on exhaustion; others abort |
| Page mapping from user code (`mmap`) | missing | VERIFIED | `rattle/logic/linux/calls/src/Calls.antt:533-539`, `rattle/docs/GUIDE.md:278` | only MIR's `map_pages`, `unmap_pages`, `remap_pages` reach it |
| Runtime start-up without libc | exists | VERIFIED | `rattle/compiler/backend/runtime/src/thread.rt:48`, `launch.rt:4-7`, `inputs.rt:4-5` | claims the Linux stack, reads `argv` and `envp`, ignores `SIGPIPE` |
| Panic and abort | exists | VERIFIED | `rattle/compiler/backend/runtime/src/lib.rt:214-230`, `rattle/library/third_party/rust/core/src/panicking.rt:7-8,87` | abort only; message of at most 1,024 bytes goes to standard error |
| Unwinding, `catch_unwind` with `Err`, backtraces | missing | VERIFIED | `rattle/library/std/README.md:97-98` | `catch_unwind` never gives `Err`; a `Backtrace` has no frames |
| Threads (`spawn`, `join`, `scope`, `Builder`, stack size) | exists | VERIFIED | `rattle/library/std/src/thread.rt:129-264`, `rattle/library/std/src/thread/builder.rt:18-55`, `rattle/compiler/backend/runtime/src/thread.rt:212-214` | implemented with `clone`; lock levels rule out deadlock for total code |
| Mutex, RwLock, Condvar, Once, OnceLock, LazyLock, Barrier | exists | VERIFIED | `rattle/library/std/src/sync/`, `rattle/library/os/src/lock.rt`, `rattle/library/os/src/semaphore.rt`, `rattle/library/std/README.md:18,131-142` | plain `Condvar` has no timed wait |
| Atomics | exists | VERIFIED | `rattle/library/core/src/sync/atomic/plain.rt:12-30`, `rattle/library/core/src/sync/atomic.rt:12-28` | every read acquires and every write releases; only `SeqCst` differs |
| Channels (`sync::mpsc`) | partial | VERIFIED | `rattle/library/third_party/rust/std/src/lang/rust/sync/mpsc.rt:19-117`, `rattle/library/std/README.md:146` | Rust dialect only; a queue under a mutex; proved safe, delivery only tested |
| Futures, `async`, `Waker` | partial | VERIFIED | `rattle/library/core/src/future.rt:15`, `rattle/library/std/src/task.rt:8-13`, `rattle/docs/GUIDE.md:255-257` | language and traits exist; no executor |
| Executor, reactor, async I/O | missing | ABSENT | searched `block_on`, `Executor` in `rattle/library`, `rattle/examples`, `rattle/tests`: only test programs define their own (`rattle/tests/dialect/async_blocks/src/main.rs:26-35`) | |
| Monotonic and wall clocks | exists | VERIFIED | `rattle/library/std/src/time/clock.rt:12-13,78-80`, `rattle/library/std/src/time/instant.rt:16-33`, `rattle/compiler/backend/runtime/src/vdso.rt:4-8` | `clock_gettime` through the vDSO when found |
| Sleep | exists | VERIFIED | `rattle/library/std/src/thread/sleeping.rt:12-35` | loops on `nanosleep` |
| Timers (`timerfd`) | partial | VERIFIED | `rattle/logic/linux/calls/src/Calls.antt:154-157` | raw calls only; POSIX timers and `setitimer` are refused (`Calls.antt:558-560`) |
| Randomness | partial | VERIFIED | `rattle/library/std/src/os/linux.rt:2584-2598`, `rattle/library/std/src/collections/hash_map/random_state.rt:34`, `rattle/library/std/src/net/dns/exchange.rt:98-107` | `getrandom` call only; no generator type in the library |
| File system (`fs`, `File`, `OpenOptions`, directories, metadata) | exists | VERIFIED | `rattle/library/std/src/fs/`, `rattle/library/std/README.md:15,40,113-116` | the only area with claim-based IO contracts |
| Standard input and output | exists | VERIFIED | `rattle/library/std/src/io/input.rt`, `rattle/library/std/src/io/output.rt`, `rattle/library/std/README.md:102-107` | `stdout` has no IO contract; `StdoutSession` and `io::write` do |
| Process control (`exit`, `id`) | partial | VERIFIED | `rattle/library/third_party/rust/std/src/process.rt:15-44`, `rattle/library/std/README.md:122` | no `Command`; `fork` and `execve` are refused (`Calls.antt:551-552`) |
| Environment and arguments | partial | VERIFIED | `rattle/library/std/src/env.rt:41-127`, `rattle/library/std/README.md:117-118` | nothing sets a variable |
| Signals | partial | VERIFIED | `rattle/library/std/src/signal.rt:4-8`, `rattle/library/std/README.md:120` | seven signals, read through `signalfd4`; no handlers |
| TCP sockets | exists | VERIFIED | `rattle/library/third_party/rust/std/src/net/tcp.rt:20-160,325-410` | blocking; `#[partial] #[never_panics] #[unconfined]`; no functional contract |
| UDP sockets | exists | VERIFIED | `rattle/library/third_party/rust/std/src/net/udp.rt:13-258` | `bind`, `connect`, `send_to`, `recv_from`, `peek`, timeouts, TTL, multicast; same marks |
| Unix domain sockets | exists | VERIFIED | `rattle/library/third_party/rust/std/src/os/unix/net.rt:27,288,387` | no control data, so no descriptor passing (`rattle/library/std/README.md:110`) |
| IP and socket address types, parsing, display | exists | VERIFIED | `rattle/library/std/src/net/ipv4.rt`, `ipv6.rt`, `rattle/library/third_party/rust/std/src/net/parse.rt`, `socket_addr.rt`; proofs under `rattle/library/std/proofs/System/Net/` | these carry `ensures` clauses (23 in `parse.rt`) |
| DNS | exists | VERIFIED | `rattle/library/std/src/net/dns.rt:4`, `rattle/library/std/src/net/dns/exchange.rt:4`, `rattle/library/std/README.md:121` | RFC 1035 stub resolver over UDP then TCP; reads `/etc/hosts` and `/etc/resolv.conf` |
| `epoll`, `poll`, `ppoll`, `select`, `pselect6`, `eventfd` | partial | VERIFIED | `rattle/logic/linux/calls/src/Calls.antt:142-160,355-360`, `rattle/library/std/src/os/linux.rt:2151-2168` | raw wrappers only; buffers are byte slices |
| `io_uring` | missing | ABSENT | searched `io_uring` under `rattle/logic/linux` and `rattle/library`: no match; `rattle/docs/GUIDE.md:278`, `rattle/docs/REFERENCE.md:521` | DOCUMENTED UPSTREAM: the machine model does not carry it out either (`x86-model/x86-user/docs/COVERAGE.md:31-33`) |
| `sendmmsg`, `recvmmsg` | missing | VERIFIED | `rattle/logic/linux/calls/src/Calls.antt:568-569` | refused: "These make several requests, and MIR's calls make one" |
| Raw, packet, netlink sockets | missing | VERIFIED | `rattle/logic/linux/calls/src/SystemCalls.antt:43-53` | `socket` passes only for three families and plain stream or datagram kinds |
| Socket options | partial | VERIFIED | `rattle/logic/linux/calls/src/Calls.antt:290-350` | 28 `setsockopt_*` and 28 `getsockopt_*`; no `SO_BINDTODEVICE`, `IP_PKTINFO`, `IP_TOS`, `IP_MTU_DISCOVER`, `SO_MARK` |
| TUN and TAP devices | missing | VERIFIED | `rattle/logic/linux/calls/src/Calls.antt:284-289,415-420` | `ioctl` has six commands; none creates or configures a network device |
| Sandboxing calls (`landlock`, `prctl` no-new-privs) | partial | VERIFIED | `rattle/logic/linux/calls/src/Calls.antt:144,225-230,369` | `seccomp` is refused (`Calls.antt:584-585`) |
| System call contract mechanism | exists | VERIFIED | `rattle/library/std/generate-linux.sh:5`, `rattle/library/std/src/os/linux.rt:4-30`, `rattle/library/std/README.md:13-14` | generated from `rattle/logic/linux/signatures` |
| FFI to C and Rust | exists | VERIFIED | `rattle/compiler/backend/abi/ffi/README.md`, `rattle/bazel/foreign.bzl`, `rattle/bazel/rules.bzl:450,463` | contracts are axioms; libc starts the process |
| SIMD (`Simd<T, N>`) | exists | VERIFIED | `rattle/library/core/src/simd/`, `rattle/docs/GUIDE.md:259-261` | portable vector type; no `core::arch` (`rattle/docs/GUIDE.md:277`) |
| Inline assembly (`asm fn`) | partial | VERIFIED | `rattle/logic/assembly/README.md:62-77`, `rattle/docs/GUIDE.md:269,277` | verified machine code functions; no `asm!`; no AES, SHA or ADX instructions |
| Cryptography (ciphers, AEAD, curves, signatures, KDF, MAC) | missing | ABSENT | searched tracked file names outside `rattle/antt` for aes, chacha, poly1305, blake, curve, x25519, ed25519, hmac, hkdf, cipher, aead, gcm, noise, tls: no source file | license-only folders exist for `sha2`, `cipher`, `crypto-common`, `primeorder`, `ppv-lite86` |
| Hash functions | partial | VERIFIED | `rattle/library/third_party/rust/core/src/hash/sip.rt:3`, `rattle/library/third_party/wyhash/core/src/hash/fold.rt:3-6`, `rattle/examples/zlib/format/src/adler32.rt` | non-cryptographic; SHA-256 exists only as two MIR vector operations |
| Constant-time guarantees | missing | VERIFIED | `rattle/docs/THREAT_MODEL.md:17`, `rattle/docs/THREAT_MODEL_DETAILS.md:260`, `rattle/logic/assembly/README.md:77` | upstream makes no claim about timing |
| Serialization framework | missing | ABSENT | searched tracked file names outside `rattle/antt` for json, serial, bincode, protobuf, cbor, base64, varint, leb128 | only a JSON writer inside a tool and a varint test program; integer byte conversions exist (`rattle/library/core/src/num/bytes.rt:12-19`) |
| Ported third party code | exists | VERIFIED | `rattle/library/third_party/`, `rattle/third_party/` | details below |

## Details per topic

### Library crates and proof status

All rows VERIFIED from the build files and directory listings. "Unproved" is the `unproved` attribute of `rattle_library`, documented as "Modules ... that its theorem leaves out, but for what the others use. A program that needs the rest gets no verdict" (`rattle/bazel/proofs.bzl:302`).

| Crate | Purpose | Depends on | Unproved modules |
|---|---|---|---|
| `core` | Types, traits, numbers, slices, text, iterators, cells, atomics, `Simd`, futures; needs no operating system (`rattle/library/core/README.md:11`) | none (`uses_core = False`) | `any-outline-unproved` (`rattle/library/core/src/any/outline.rt:36`), `mem-unproved` (`core/src/mem/unproved.rt`), `object-unproved` (`core/src/object.rt:220`), `slice-disjoint-unproved` (`core/src/slice/disjoint/unproved.rt`) |
| `os` | What needs an operating system but no heap: `lock`, `semaphore`, `thread_local` (`rattle/library/os/README.md`) | `core` | none |
| `access` | Thread locals with an initializer and a safe accessor (`rattle/library/access/src/lib.rt:4-6`) | `os` | none |
| `heap` | The default allocator, a heap per thread from which any thread may free (`rattle/library/heap/README.md`) | `access`, `os` | none |
| `global` | Declares the program's allocator as `extern "Rattle"` functions that a later crate defines (`rattle/library/global/src/lib.rt:4-11`) | `core` | none |
| `alloc` | `Vec` and `Box` for code with no `std` (`rattle/library/alloc/README.md`) | `global` | `alloc-unproved`, `object-unproved`, `vec-unproved` (`rattle/library/alloc/src/alloc/unproved.rt`, `alloc/src/object/unproved.rt`, `alloc/src/vec/unproved.rt`) |
| `std` | `Arc`, `String`, formatting, `fs`, `io`, `net`, `thread`, `sync`, `time`, `env`, `process`, `signal` (`rattle/library/std/README.md:3`) | `access`, `alloc`, `global`, `heap`, `os` | `error-unproved`, `object-unproved`, `rc-object-counts-unproved`, `string-unproved`, `sync-arc-object-counts-unproved` (`rattle/library/std/src/error/unproved.rt`, `std/src/object/unproved.rt`, `std/src/rc/object/counts/unproved.rt`, `std/src/string/unproved.rt`, `std/src/sync/arc/object/counts/unproved.rt`) |
| `arena` | An allocator that cuts blocks from one block and takes them all back at once (`rattle/library/arena/README.md`) | `core` | none |
| `bump` | A bump allocator that can be the global one; freeing does nothing (`rattle/library/bump/README.md`) | `core` | none |

- VERIFIED: the networking, time, thread and system call modules are not in any unproved list, and proof files for them exist: `rattle/library/std/proofs/System/Linux/Wrappers.antt`, `rattle/library/std/proofs/System/Linux/Sockets.antt`, `rattle/library/std/proofs/System/Net/`, `rattle/library/std/proofs/Invariants/Net.antt`, `rattle/library/std/proofs/Invariants/Dns.antt`, `rattle/library/std/proofs/System/Time.antt`, `rattle/library/std/proofs/Concurrency/Thread/`.
- DOCUMENTED UPSTREAM: "All but a few modules of the library are proven safe, but most of it doesn't have functional contracts yet" (`rattle/docs/GUIDE.md:279`).
- VERIFIED: 253 files under `rattle/library` are symbolic links into `rattle/library/third_party` (git index mode 120000): 122 in `core`, 111 in `std`, 11 in `alloc`, 7 in `heap`, 1 each in `arena` and `os`. For example `rattle/library/std/src/net/udp.rt` points at `rattle/library/third_party/rust/std/src/net/udp.rt`.
- Docs versus code: `rattle/README.md` (Layout table) describes `library/` as "`core`, `alloc`, `std` and the allocators". The tree also has `os`, `access` and `global`, which the same README passes to `--library-crates` (`rattle/README.md:45-47`). No contradiction, only an incomplete summary.

### Memory management and allocators

- VERIFIED: `Global` is the allocator that a program marks `#[global_allocator]`, or else `Heap` (`rattle/library/std/README.md:11`). A `try_` method gives `Err` when the allocator has no room, and any other aborts (`rattle/library/std/README.md:12`).
- VERIFIED: `heap` contains files ported from mimalloc (`rattle/library/third_party/mimalloc/heap/src/page.rt:1-7` and four more files in that folder).
- DOCUMENTED UPSTREAM: "`Vec` and `Box` take an allocator, but `String`, the maps, `VecDeque`, `Rc` and `Arc` don't" (`rattle/docs/REFERENCE.md:521`).
- DOCUMENTED UPSTREAM: the heap never aborts for lack of memory; it keeps up to 64 empty segments (128 MiB) mapped; "No proof bounds memory or time" and "No contract rules out a leak" (`rattle/library/heap/README.md`, section "Limits").
- VERIFIED: user code cannot call `mmap`, `munmap`, `mprotect`, `mremap`, `madvise`, `mlock` or `brk`. They are in `left_out`, with the reasons "The runtime or Linux makes these, for MIR's own operations" and "These name or change the process's pages, which only MIR's own operations may do" (`rattle/logic/linux/calls/src/Calls.antt:533-539`).
- VERIFIED: MIR operations `map_pages`, `unmap_pages`, `remap_pages`, `spawn`, `wait`, `wake` are the path to memory, threads and futexes (`rattle/compiler/lower/src/emitter/calls.rt:694-699`); the runtime implements them with `mmap`, `munmap`, `mremap`, `madvise`, `clone`, `futex`, `sched_yield` (`rattle/compiler/backend/runtime/src/linux.rt:15-43`).
- Consequence, VERIFIED: `mlock` is refused, so key material cannot be pinned in memory from verified code.

### Runtime start-up, panics and aborts

- VERIFIED: the crate header states its job: "What a program needs in order to run on x86-64 Linux with no libc: a way to start, and a routine for each MIR operation that calls the kernel" (`rattle/compiler/backend/runtime/src/lib.rt:4-8`). Target is `x86_64-linux` only (`lib.rt:10`).
- VERIFIED: routines emitted: `_start`, `_overflow`, `_map_pages`, `_unmap_pages`, `_spawn`, `_wait`, `_wake`, `_ignore_action`, `_panic`, `_remap_pages`, the settings block, the input bounds, an optional `_report`, and one routine per wanted system call (`lib.rt:158-176`).
- VERIFIED: start-up claims the stack that Linux made as far down as `RLIMIT_STACK` and memory allow (`rattle/compiler/backend/runtime/src/launch.rt:4-7`), uses `sysinfo` and `getrlimit` (`launch.rt:106,133`), leaves arguments and environment where Linux put them (`inputs.rt:4-5`), looks up `__vdso_clock_gettime` (`vdso.rt:4-8,237`), and ignores `SIGPIPE` so that a write to a closed pipe gives an error (`thread.rt:167`).
- VERIFIED: a system call routine zero-extends narrow arguments, moves `rcx` to `r10`, issues the call and returns; `clock_gettime` first tries the vDSO (`lib.rt:264`, function `system_call`).
- VERIFIED: `_panic` is `ud2`, which kills the process with SIGILL; `_overflow` is `int3` followed by `ud2` (`lib.rt:214-230`).
- VERIFIED: core's panic path writes at most 1,024 bytes through the pseudo call `report` (`rattle/library/third_party/rust/core/src/panicking.rt:7-8,87,101`). The runtime implements it as a special form of `pwritev2` to standard error, "so a trace or a filter can tell a report from its writes" (`rattle/compiler/backend/runtime/src/report.rt:4,21-22`).
- DOCUMENTED UPSTREAM: `panic!` and `assert!` print their message only in an unconfined crate; a panic hook runs only for some panics; `thread::panicking` is always `false` (`rattle/library/std/README.md:96-97`).
- VERIFIED: with foreign code the start-up differs: "libc starts the process, and each Rattle thread is a pthread" (`rattle/compiler/backend/abi/ffi/README.md`, section "Building"). The runtime has a second start path for that case (`rattle/compiler/backend/runtime/src/thread.rt:72-73`) and a library start path that "No theorem covers" (`rattle/compiler/backend/runtime/src/library.rt:4`).

### Threads, locks, atomics, channels

- VERIFIED: a spawned thread shares "its parent's memory, directories, files, signal handlers and semaphores" and joins its thread group (`rattle/compiler/backend/runtime/src/thread.rt:27-28`). Each has a mapped region with a reserve, the stack and the thread locals (`thread.rt:6-8`). Two slots cache the region of an ended thread (`slots.rt:4-6`).
- VERIFIED: API: `spawn`, `spawn_with_stack`, `spawn_detached`, `spawn_endless`, `join`, `join_with_stack`, `yield_now`, `Builder`, scoped threads, `available_parallelism`, `sleep`, `try_sleep` (`rattle/library/std/src/thread.rt:40-346`, `thread/builder.rt:18-55`, `thread/parallelism.rt:12`, `thread/sleeping.rt:12-35`).
- DOCUMENTED UPSTREAM: `spawn` aborts when refused a thread; a `Builder` gives `Err` with error 11; `Builder::name` does nothing; a `JoinHandle` has no `thread` or `is_finished` (`rattle/library/std/README.md:126,135`).
- DOCUMENTED UPSTREAM: a `Mutex<T, Leveled>` with a level makes `lock` total on a fair run, and its holder "can do no IO meanwhile, since any system call may block"; a `Mutex<T>` with no level can deadlock and only partial code may take it (`rattle/library/std/README.md:18`).
- DOCUMENTED UPSTREAM: plain `Condvar` has no timed wait; the Rust dialect's `Condvar` has timed waits and is proved safe (`rattle/library/std/README.md:131,145`).
- VERIFIED: atomics are `Atomic<T>` with aliases `AtomicBool` through `AtomicUsize` and `AtomicPtr` (`rattle/library/core/src/sync/atomic/plain.rt:12-30`). "Every read acquires and every write releases, so only `SeqCst` differs from the rest" (`rattle/library/core/src/sync/atomic.rt:12`).
- VERIFIED: `sync::mpsc` has `channel`, `sync_channel`, `Sender`, `SyncSender`, `Receiver` with `recv`, `try_recv`, `recv_timeout` (`rattle/library/third_party/rust/std/src/lang/rust/sync/mpsc.rt:19-117`). DOCUMENTED UPSTREAM: "Only the dialect has `sync::mpsc`. A channel is a queue under a mutex ... It is proved safe, and only tests check what it delivers" (`rattle/library/std/README.md:146`).
- VERIFIED: the lock and semaphore primitives live in `os` with their own proof files (`rattle/library/os/proofs/Lock/`, `rattle/library/os/proofs/Semaphore/`).

### Async and futures

- VERIFIED: `Future`, `IntoFuture`, `Pending`, `Ready`, `poll_fn` (`rattle/library/core/src/future.rt:9-49`); `Context`, `Poll`, `Task`, `Waker`, `RawWaker`, `RawWakerVTable`, `Wake` (`rattle/library/std/src/task.rt:8-13`).
- DOCUMENTED UPSTREAM: pinning is part of the language; `async` blocks and `async fn` take contract clauses; `async` closures are more limited (`rattle/docs/GUIDE.md:255-257`).
- DOCUMENTED UPSTREAM: "Code that calls `Waker::wake_by_ref` can't be proved not to panic" (`rattle/library/core/README.md`, section "What isn't proved").
- ABSENT: an executor, a reactor, async sockets or async timers. Searched `block_on` and `Executor` in `rattle/library`, `rattle/examples` and `rattle/tests`: the only hits are test programs that define a busy-poll `block_on` over `Waker::noop()` (`rattle/tests/dialect/async_blocks/src/main.rs:26-35`, `rattle/tests/dialect/executor/src/main.rs:68`).

### Timers and clocks

- VERIFIED: two clocks, `CLOCK_REALTIME` (0) and `CLOCK_MONOTONIC` (1), read through `linux::clock_gettime` (`rattle/library/std/src/time/clock.rt:12-13,78-80,93,105`).
- VERIFIED: `Instant::now` is `#[partial] #[unconfined]` and carries `io` clauses that tie the result to the logged clock read (`rattle/library/std/src/time/instant.rt:16-24`); `try_now` returns `io::Result` and never panics (`instant.rt:27-33`).
- DOCUMENTED UPSTREAM: "That `Instant` never goes back is a premise, `NeverGoesBack`, which a claim may assume of one thread's calls"; arithmetic is exact in nanoseconds, "though nothing relates that number to their `<` yet" (`rattle/library/std/README.md:40`).
- VERIFIED: `sleep` aborts if Linux refuses; `try_sleep` loops on `nanosleep` while interrupted (`rattle/library/std/src/thread/sleeping.rt:12-35`).
- VERIFIED: `timerfd_create`, `timerfd_settime`, `timerfd_gettime`, `clock_nanosleep`, `nanosleep` are allowed raw calls (`rattle/logic/linux/calls/src/Calls.antt:154-157,352-353`). No library type wraps `timerfd` (searched `timerfd` in `rattle/library`: only `rattle/library/std/src/os/linux.rt`).
- VERIFIED: signal-delivering timers are refused: `alarm`, `setitimer`, `timer_create` and kin (`Calls.antt:558-560`).

### Randomness

- VERIFIED: `linux::getrandom(buffer, flags)` is the only source (`rattle/library/std/src/os/linux.rt:2584-2598`, raw declaration at `linux.rt:6141-6142`). Its contract says a `getrandom` call was made and which buffer changed; it says nothing about the bytes.
- VERIFIED: users in the library: `RandomState` for hash maps (`rattle/library/std/src/collections/hash_map/random_state.rt:34`) and the DNS query id (`rattle/library/std/src/net/dns/exchange.rt:98-107`).
- DOCUMENTED UPSTREAM: the default hasher `FoldState` has a fixed seed, "so use `RandomState` for keys that an adversary picks. Making one of those is IO" (`rattle/library/std/README.md:168`).
- ABSENT: a random number generator type in the library. `rand_xoshiro` code appears only in tests (`rattle/library/third_party/rand_xoshiro/heap/tests/stress/src/main.rt`, `rattle/library/third_party/rand_xoshiro/std/tests/float_error/src/main.rt`) and in compiler tests.

### File system and standard streams

- VERIFIED: `fs` covers files, options, directories, metadata, links, renames, removal, ownership, times, extended attributes and the working directory (`rattle/library/std/src/fs/`).
- DOCUMENTED UPSTREAM: a `File` owns its part of the system call log; a program with a claim reads and writes through `fs::logged::Logged`; a claim on files allows only the calls that `specs/System/Files.antt` lists (`rattle/library/std/README.md:15,40`).
- DOCUMENTED UPSTREAM: `stdout` is line buffered only under an unconfined `main`; an abort such as a bad index loses an unfinished line (`rattle/library/std/README.md:106`).
- DOCUMENTED UPSTREAM: vectored reads and writes use only the first 1,024 buffers (`rattle/library/std/README.md:109`).

### Networking

All socket code is in the `std` crate and is listed as proved (not in `unproved`). VERIFIED unless marked.

| Item | What exists | Contract | Marks |
|---|---|---|---|
| `socket` | `Socket::new` for `AF_UNIX`, `AF_INET`, `AF_INET6` with `SOCK_STREAM` or `SOCK_DGRAM`, always `SOCK_CLOEXEC`, protocol 0 (`rattle/library/third_party/rust/std/src/net/socket.rt:27-35,72-84`) | none at this level; the raw call requires `may_pass "socket"` (`rattle/library/std/src/os/linux.rt:2357-2370`) | `#[partial] #[never_panics] #[unconfined]` |
| `bind` | `Socket::bind`, address of 1 to 128 bytes (`socket.rt:116-125`); `UdpSocket::bind`, `TcpListener::bind` try each resolved address (`rattle/library/third_party/rust/std/src/net/udp.rt:16-40`) | none | same |
| `listen`, `accept` | `accept4` with `SOCK_CLOEXEC`, retried on `EINTR` (`socket.rt:127-146`) | none | same |
| `connect` | blocking, retried on `EINTR`; `connect_timeout` uses non-blocking mode and `poll` (`socket.rt:148-208`) | none | same |
| stream read | `io::read` on the descriptor (`socket.rt:244-260`) | `ensures { specs.streams.AtMost buffer.old result }` only | same |
| stream write | `sendto` with `MSG_NOSIGNAL` (`socket.rt:262-271`) | `ensures { specs.streams.AtMost bytes.now result }` only | same |
| `sendto` | `Socket::send_to` (`socket.rt:314-323`); `UdpSocket::send_to` | none | same |
| `recvfrom` | `Socket::receive`, `receive_data`, with optional `MSG_PEEK` (`socket.rt:285-312`) | none | same |
| `recvmsg`, `sendmsg` | `io::send_message`, `io::receive_message` (`rattle/library/std/src/io/messages.rt:32,75`) | none stated for the methods (`rattle/library/std/README.md:109-110`) | unconfined |
| `shutdown`, `getsockname`, `getpeername` | `socket.rt:210-240` | none | same |
| socket options | timeouts, `TCP_NODELAY`, TTL, broadcast, multicast, buffers and more (`rattle/library/third_party/rust/std/src/net/socket/options.rt`) | none | same |
| `poll` | used internally for `connect_timeout` (`socket.rt:196-208`); raw `linux::poll`, `ppoll` | raw contract only | `#[partial] #[unconfined]` |
| `select`, `pselect6` | raw wrappers only (`rattle/logic/linux/calls/src/Calls.antt:357-358`) | raw contract only | `#[partial] #[unconfined]` |
| `epoll` | raw `epoll_create`, `epoll_create1`, `epoll_ctl_add`, `epoll_ctl_del`, `epoll_ctl_mod`, `epoll_wait`, `epoll_pwait`, `epoll_pwait2` (`Calls.antt:148-160,359-360`); events are a byte slice of 12 bytes each (`rattle/library/std/src/os/linux.rt:2151-2168`) | raw contract only | `#[partial] #[unconfined]` |
| `io_uring` | ABSENT (searched `io_uring` in `rattle/logic/linux` and `rattle/library`); DOCUMENTED UPSTREAM: among the calls that the machine model "neither carries out nor fails" (`x86-model/x86-user/docs/COVERAGE.md:31-33`) | | |
| DNS | `net::dns::Resolver::look_up`, stub resolver per RFC 1035, UDP then TCP for long answers (`rattle/library/std/src/net/dns.rt:4,17-23`, `rattle/library/std/src/net/dns/exchange.rt:4`); `ToSocketAddrs` lookup in `rattle/library/third_party/rust/std/src/net/lookup.rt` | none | `#[partial] #[never_panics] #[unconfined]` |
| addresses | `Ipv4Addr`, `Ipv6Addr`, `IpAddr`, `SocketAddr`, parsing and display | functional `ensures` clauses exist (23 in `parse.rt`, 23 in `ipv6.rt`, 21 in `socket_addr.rt`, 14 in `ipv4.rt`, counted by text search) | not partial, with few exceptions |

- VERIFIED: attribute counts by text search: `udp.rt` has 36 functions, 34 `#[partial]`, 34 `#[unconfined]`, 33 `#[never_panics]`, 0 `requires`, 0 `ensures`. `tcp.rt` has 51 functions, 48 `#[partial]`, 48 `#[unconfined]`, 46 `#[never_panics]`, 0 `ensures`. `os/unix/net.rt` has 69 functions, 66 `#[partial]`, 65 `#[unconfined]`.
- Meaning of the marks, DOCUMENTED UPSTREAM: `#[unconfined]` means "The function may exit and do any IO"; `#[total]` code does no IO because "A system call may block" (`rattle/docs/GUIDE.md:94-95`). So socket code can be proved memory safe and panic free, but it cannot be `#[total]`.
- DOCUMENTED UPSTREAM: "Clocks, `sleep`, sockets, `process::id` and `process::exit` need an unconfined function, and so does dropping a socket or an `OwnedFd`. A claim allows only the clocks" (`rattle/library/std/README.md:119`). So a program whose `main` carries an IO claim cannot use the `std::net` types under that claim.
- DOCUMENTED UPSTREAM: "nothing says that `poll` answers for each entry, that its count is at most their number, or that `recvfrom` gives a sender" (`rattle/library/std/README.md:32`).
- DOCUMENTED UPSTREAM: "A socket writes by `sendto`, so a limit that allows that also allows `send_to` any address" (`rattle/library/std/README.md:119`).
- VERIFIED: `UdpSocket` doc: "Receiving a datagram that is too long for the buffer loses its end" (`udp.rt:13`).
- VERIFIED: tests that run sockets are tagged `needs_loopback` and `manual` (`rattle/tests/defs.bzl:152`); DOCUMENTED UPSTREAM: they "run only when named" (`rattle/library/std/README.md:119`). Programs with proofs that use raw socket calls over loopback: `rattle/tests/programs/linux/sockets`, `rattle/tests/programs/linux/options`, `rattle/tests/programs/linux/tcp` (`rattle/tests/programs/README.md:28-30`).
- VERIFIED: the logic's reason for the family limit: "Another type or protocol can give a socket of another family, or start the loader of modules" (`rattle/logic/linux/calls/src/SystemCalls.antt:46`). The allowed set is `AF_UNIX`, `AF_INET`, `AF_INET6`; stream with protocol 0 or TCP; datagram with protocol 0 or UDP; seqpacket for `AF_UNIX` only (`SystemCalls.antt:43-53`).
- VERIFIED: flag tests for raw calls. `sendto` passes any flag except `MSG_PROBE`, `MSG_ZEROCOPY` and `MSG_FASTOPEN`; `recvfrom` passes any flag except `MSG_OOB`, `MSG_TRUNC` and `MSG_SOCK_DEVMEM`, and needs a non-null address buffer unless the `recvfrom_no_address` form is used (`rattle/logic/linux/calls/src/SystemCalls.antt:72-78,99-100,112`). So `MSG_DONTWAIT` passes, and asking for a datagram's real length with `MSG_TRUNC` does not.
- VERIFIED: socket options are limited to named entries; the comment says "Only these options. Some others follow pointers, or make a kind of socket that the model leaves" (`rattle/logic/linux/calls/src/Calls.antt:290`). `SO_LINGER` must be off or zero (`rattle/library/std/src/os/linux.rt:21`).

### System call layer

- VERIFIED: 293 `#[system_call = ".."]` wrappers in `rattle/library/std/src/os/linux.rt` and 24 declarations in `rattle/library/std/src/intrinsics.rt:132-223`. Compared by name: `vetted` (301) minus the wrappers leaves exactly `preadv`, `preadv2`, `pwritev`, `pwritev2`, `readv`, `recvmsg`, `sendmsg`, `writev`; no wrapper is outside `vetted`; `vetted` equals the runtime table `rattle/compiler/backend/runtime/src/calls.rt` (301 entries).
- VERIFIED: how a call gets its contract. `rattle/library/std/generate-linux.sh` "Writes src/os/linux.rt and its proofs from the table of signatures" in `rattle/logic/linux/signatures` (`generate-linux.sh:5`). Each wrapper has: `requires` on buffer sizes; `requires may_pass` for calls whose arguments are tested; `ensures { specs.linux.Made (request "name" [numbers] [inputs]) [buffers] result }`; `panics_only_if { ⊥ }`; a `spec` that limits effects to that call; and a second contract in `always io` and `ensures io` for callers that claim which calls the program makes (`rattle/library/std/src/os/linux.rt:2497-2511`).
- DOCUMENTED UPSTREAM: "The logic knows no system call by name. It logs each call whole ... A call is declared by name. Its signature comes from `logic/linux/signatures`, and the link checks that against the platform's table" and "`os::linux` has a thin wrapper for each call, with a contract that says only which call it made ... Any other gets `Made`, which says that such a call could give this result, and not that one happened" (`rattle/library/std/README.md:13-14`).
- VERIFIED: conventions in the file header: an answer from -4095 to -1 is minus an error number; "Any call may wait forever"; slices stand for pointers; a call that closes or replaces a descriptor is `unsafe` (`rattle/library/std/src/os/linux.rt:4-30`).
- VERIFIED: the policy for adding a call: "Before allowing one, check that it can't break what the compiler's theorem assumes, alone or with the others, since no proof will. Then move it to `vetted`, put any test of its arguments in `may_pass` and in `Signatures.tests`, and run `../../generate.sh`" (`rattle/logic/linux/calls/src/Calls.antt:4-8`). So adding a call is a trusted edit to the logic, not only a library change.
- VERIFIED: allowed groups include files and directories, `pipe2`, `eventfd`, `epoll`, `timerfd`, `inotify`, `signalfd4`, sockets, `getrandom`, clocks, `fcntl` and `ioctl` by command, socket options by name, System V and POSIX message queues, semaphores, `landlock`, `prctl` by command, scheduling queries and `uname` (full name list in `rattle/logic/linux/calls/src/Calls.antt:28-388`).
- VERIFIED: refused groups with reasons (`Calls.antt:531-596`): process creation (`fork`, `vfork`, `execve`, `execveat`, `wait4`), signals sent to the process, POSIX timers, `sigaltstack`, `setrlimit`, `sendmmsg` and `recvmmsg`, scheduler changes, identity changes (`setuid` family), `seccomp`, mounts, `unshare`, `setns`, and the memory calls.
- VERIFIED: assumption stated by upstream: "a kernel that behaves as Linux 6.18 intends" and "no seccomp filter blocks a call that the runtime needs" (`rattle/docs/THREAT_MODEL.md:33-39`).

### FFI and trusted foreign code

- VERIFIED: three kinds of `extern` block: `extern "C"` (imports, callbacks, exports with `#[unsafe(no_mangle)]`), `extern "Rust"` (opaque types and functions by `rust_path` and `rust_name`), and `extern "Rattle"` (functions and types that a later crate defines, used by `global` for the allocator) (`rattle/compiler/backend/abi/ffi/README.md`, sections "C", "Rust", "Rattle").
- VERIFIED: build side: a crate names its libraries in `cc_deps` or `rust_deps` (`rattle/bazel/rules.bzl:450,463`); `rattle/bazel/foreign.bzl` compiles generated shims as a Rust crate (`compile_shims`), links the image with `rust_binary` (`link_image`) or builds a static library with `-Wl,-z,nodelete` (`image_library`). "The image is linked with Rust's toolchain and std even if there are only `cc_deps`, which can add a few megabytes of trusted code" (`ffi/README.md`, section "Building").
- VERIFIED: what is trusted: "A foreign function has a contract like any other, and its crate's theorem takes that as a hypothesis"; "No proof checks an import's contract"; "An `io` clause says nothing of the system calls that foreign code makes" (`ffi/README.md`, sections "What is proved" and "Writing an axiom").
- VERIFIED: a proved binary must list its axioms: `rattle_binary(name = "app", axioms = ["app::strlen", "app::ffi::*", "zlib"], cc_deps = [])`; the verdict prints each axiom and writes them to a `.axioms` file (`ffi/README.md`, section "With a verdict").
- VERIFIED: a verdict with axioms refuses an `extern "C" fn`, any use of a pointer to one, an `asm fn`, and an import "whose contract is about IO or locks" (`ffi/README.md`, section "What is proved").
- DOCUMENTED UPSTREAM: "Calling a foreign function takes its contract as an axiom, and no theorem covers the resulting executable. A program that foreign code calls into needs `proved = False`" (`rattle/docs/GUIDE.md:280`); "These programs are only verified down to MIR, so we also trust the backend's handling of them, the linker, libc and everything else in the executable" (`rattle/docs/THREAT_MODEL.md:43-45`).
- ABSENT: C source files inside `rattle/library` (the library crates declare no `cc_deps`; checked all nine `BUILD.bazel` files).

### SIMD, intrinsics and inline assembly

- VERIFIED: `Simd<T, N>` lives in `rattle/library/core/src/simd/` (20 files: lanes, masks, shuffles, casts, memory, elementary functions).
- DOCUMENTED UPSTREAM: `N` is a power of two up to 64; integer lanes wrap; each operation specifies what happens in a single lane (`rattle/docs/GUIDE.md:259-261`).
- VERIFIED: processors: a build may name `x86-64-v3` or `x86-64-v4+vbmi2+vnni+vpopcntdq` (`rattle/bazel/proofs.bzl:299`).
- VERIFIED: an `asm fn` holds machine code verified against a contract (`rattle/docs/GUIDE.md:269`). Limits: it is free, total and not generic; it calls nothing; "There is no `push`, `pop` or integer division ... There is no AES, SHA or ADX"; "Nothing defines constant time yet" (`rattle/logic/assembly/README.md:62-77`).
- VERIFIED: no `asm fn` is defined in `rattle/library` (searched `asm fn` in `*.rt` under `rattle/library`: no match). Users are `rattle/examples/zlib`, `rattle/examples/ray_tracer`, `rattle/third_party/adler2/checksum` and tests under `rattle/tests/programs/assembly`.
- DOCUMENTED UPSTREAM: there is no `asm!`, `core::arch`, `union`, `repr(packed)`, `static mut` or `include_bytes!` (`rattle/docs/GUIDE.md:277`).

### Cryptography and hashing

Every algorithm found, VERIFIED by reading file headers:

| Algorithm | Path | Notes |
|---|---|---|
| SipHash-1-3 (`DefaultHasher`) | `rattle/library/third_party/rust/core/src/hash/sip.rt:3-29` | keyed hasher for hash maps; "adapted from `DefaultHasher` in the earlier Rattle's core" |
| Fold hasher (wyhash-derived) | `rattle/library/third_party/wyhash/core/src/hash/fold.rt:3-6` | "A fast hasher that isn't cryptographic. Its seed is fixed, so whoever picks the keys can make them collide" |
| Adler-32 | `rattle/examples/zlib/format/src/adler32.rt`, `rattle/third_party/adler2/checksum/src/lib.rt` | checksum in the zlib example, not in the library |
| SHA-256 round and schedule steps | `rattle/compiler/mir/src/rvalue.rt:149-150`, `rattle/compiler/backend/codegen/baseline/src/vector/sha256.rt:4`, `rattle/logic/semantics/denotation/tests/src/Digest.antt` | two MIR vector operations with a code generator "in ordinary instructions, as x86-64-v3 has no others". No source-level entry point was found: the lowering table maps only `simd_*` names (`rattle/compiler/lower/src/emitter/vectors.rt:41`), and `Sha256` does not occur in `rattle/compiler/lower`, `rattle/compiler/elaborate`, `rattle/compiler/types`, `rattle/compiler/known`, `rattle/compiler/body` or `rattle/library` |

- ABSENT: ciphers, AEAD, elliptic curves, signatures, key exchange, MAC, KDF, big-integer arithmetic for cryptography, TLS, Noise. Search: tracked file names outside `rattle/antt` matching aes, chacha, poly1305, blake, curve, x25519, ed25519, hmac, hkdf, cipher, aead, gcm, noise, tls. The folders `rattle/third_party/sha2`, `cipher`, `crypto-common`, `primeorder` and `ppv-lite86` hold license files only.
- VERIFIED: no constant-time claim anywhere. "We make no claims about time, memory usage or side channels" (`rattle/docs/THREAT_MODEL.md:17`); the list of things not covered includes "Anything about side channels, such as timing" (`rattle/docs/THREAT_MODEL_DETAILS.md:260`); "Nothing defines constant time yet" (`rattle/logic/assembly/README.md:77`).

### Serialization and parsing

- ABSENT: a serialization framework or codec library in `rattle/library`. Search: tracked file names outside `rattle/antt` matching json, serial, bincode, protobuf, cbor, base64, varint, leb128. Hits: `rattle/tools/tracer/src/report/json.rt` (a Trace Event Format writer inside a tool), `rattle/tests/dialect/varint` (a test program, "proved safe"), and license-only folders `rattle/third_party/serde`, `serde_json`, `bincode`, `json`.
- VERIFIED: building blocks that exist: `to_be_bytes`, `from_be_bytes` and the little-endian and native variants (`rattle/library/core/src/num/bytes.rt:12-19`), slices, `Cursor`, `Read` and `Write` (`rattle/library/std/src/io/cursor.rt`), a UTF-8 automaton (`rattle/library/third_party/postgresql/core/src/str/utf8/automaton.rt`), IP address parsing with functional contracts (`rattle/library/third_party/rust/std/src/net/parse.rt`), and the DNS message code (`rattle/library/std/src/net/dns/message.rt`).
- VERIFIED: larger verified parsers exist as examples, not library code: the zlib and deflate format parser (`rattle/examples/zlib/format/src/parser.rt`) and the expression compiler (`rattle/examples/exprc`).

### Ported third party code

- VERIFIED: `rattle/library/third_party/<project>/<crate>/...` mirrors the path of each ported file, and the crate's own tree links to it. Projects with ported files, by count of non-license files: `rust` 171 (`std` 94, `core` 67, `alloc` 9, `arena` 1), `llvm-libc` 23 (elementary functions), `core-math` 12, `hashbrown` 8, `lambda-rust` 7 (specs), `mimalloc` 5 (`heap`), `once_cell` 4, `go` 4 (float printing, quarter turns, vector copying), `arm-optimized-routines` 3, `libm` 3, `wide` 2, `wyhash` 2, `rand_xoshiro` 2 (tests), and one each for `abseil` (radix parsing), `allocator-api2` (`Box`), `boost` (hash table probe), `bstr` (encodings), `equivalent`, `google-btree` (B-tree node), `postgresql` (UTF-8 automaton).
- VERIFIED: `rattle/library/third_party` folders with license files only: `indexmap`, `itertools`, `julia`, `ruint`, `sleef`, `tokio`, `typed-path`.
- VERIFIED: the networking code is ported from Rust's standard library and carries its copyright header and "Modified by Anthropic" (`rattle/library/third_party/rust/std/src/net/socket.rt:1-8`).
- VERIFIED: `rattle/third_party` has 160 project folders and 622 tracked files. 40 folders hold ported files at mirrored repo paths, mostly for the compiler, logic and examples: `rust` 88, `lean-zip` 85, `llvm` 60, `cranelift` 15, `iris` 9, `adler2` 8, `nola` 7, `compiler-builtins` 6, `embree` 6, `llvm-libc` 6, `minirust` 5, and smaller ones. The remaining 120 hold license texts only, including `sha2`, `cipher`, `crypto-common`, `primeorder`, `ppv-lite86`, `serde`, `serde_json`, `bincode`, `smoltcp`, `tokio`, `rustix`, `polling`, `mio-signals`, `hickory-resolver`.
- UNKNOWN: why license-only folders exist for projects with no ported file (a derived idea, a removed port, or a planned one). The tree gives no per-folder explanation that was found.

## Limitations and known holes relevant to this subsystem

1. VERIFIED: one platform only, x86-64 Linux (`rattle/compiler/backend/runtime/src/lib.rt:10`), assumed to behave "as Linux 6.18 intends" with an x86-64-v3 processor (`rattle/docs/THREAT_MODEL.md:33`).
2. VERIFIED: the system call set is closed. A new call (for example `io_uring_setup`, `sendmmsg`, a TUN `ioctl`, `SO_BINDTODEVICE`) needs an edit to the trusted logic list, the signatures, the runtime table and the generated wrappers (`rattle/logic/linux/calls/src/Calls.antt:4-8`).
3. VERIFIED: a raw call's contract states which call was made, not what Linux did. Nothing says `recvfrom` gives a sender or that `poll` answers each entry (`rattle/library/std/README.md:32`).
4. VERIFIED: all socket, clock and sleep code is `#[partial] #[unconfined]`. No termination proof and no IO claim covers `std::net` (`rattle/library/std/README.md:119`).
5. VERIFIED: no cryptography, no constant-time notion, no way to lock memory (`mlock` refused), and `asm fn` has no AES, SHA or ADX instructions.
6. VERIFIED: no executor, reactor or async I/O in the library.
7. VERIFIED: FFI removes the end-to-end theorem: contracts become axioms, libc starts the process, and the verdict stops at MIR.
8. VERIFIED: 12 unproved modules; a program that reaches one gets no verdict (`rattle/library/std/README.md:36`).
9. DOCUMENTED UPSTREAM: most of the library has no functional contracts (`rattle/docs/GUIDE.md:279`); no proof bounds the heap's memory or time (`rattle/library/heap/README.md`).
10. VERIFIED: no process spawning, no signal handlers, no POSIX timers, no `setuid` family, no `seccomp`, no `unshare` or `setns` (`rattle/logic/linux/calls/src/Calls.antt:551-591`).
11. DOCUMENTED UPSTREAM: executables have function names but no line or unwind tables (`rattle/docs/GUIDE.md:283`), and a `Backtrace` has no frames (`rattle/library/std/README.md:98`).
12. VERIFIED: socket tests are tagged `manual` and `needs_loopback` (`rattle/tests/defs.bzl:152`), so a default test run does not execute them.

## Relevance to Aegis

| Aegis need | Usable today | What blocks it |
|---|---|---|
| UDP sockets | Yes, blocking `UdpSocket` over IPv4 and IPv6, with `set_nonblocking`, timeouts and `peek` (VERIFIED) | No batch I/O (`sendmmsg`, `recvmmsg` refused), no `IP_PKTINFO`, `IP_TOS`, `IP_MTU_DISCOVER`, `SO_BINDTODEVICE` or `SO_MARK` (VERIFIED: not in the option list); no functional contract |
| TCP sockets | Yes, blocking `TcpListener` and `TcpStream` with `nodelay`, TTL, read and write timeouts and `connect_timeout`; keepalive only through raw `setsockopt_keep*` calls (VERIFIED) | No functional contract beyond byte-count bounds |
| Many connections on few threads | Partly: raw `epoll_*`, `poll`, `eventfd2`, `timerfd_*` wrappers can build an event loop in unconfined code (VERIFIED they exist) | No library event loop, executor or reactor; raw buffers are untyped bytes; no `io_uring` |
| Timers and monotonic clock | Yes: `Instant` on `CLOCK_MONOTONIC`, `try_sleep`, raw `timerfd` (VERIFIED) | No timer abstraction; `Instant` monotonicity is a premise, not a theorem (DOCUMENTED UPSTREAM) |
| Randomness | `linux::getrandom` returns kernel bytes (VERIFIED) | No generator type, no contract about the bytes |
| Threads | Yes: `spawn`, scoped threads, mutexes with levels, atomics, `mpsc` in the Rust dialect (VERIFIED) | Channel delivery is tested, not proved; leveled locks forbid IO while held (DOCUMENTED UPSTREAM) |
| Asynchronous I/O | Language-level `async` and `Future` only (VERIFIED) | Executor and reactor ABSENT |
| Cryptography | Nothing usable (ABSENT) | Every primitive (AEAD, key exchange, hash, KDF) would have to be written in Rattle or linked through FFI. Writing it in Rattle gives no constant-time guarantee, because the logic defines none. Linking it through FFI turns its contracts into axioms and limits the verdict to MIR |
| Serialization | Integer byte conversions, slices, `Cursor` (VERIFIED) | No framework; wire formats must be hand-written |
| Bounded parsers and state machines | The language and proof system target this; verified examples exist (zlib format parser, UTF-8 automaton, IP address parsing with contracts) (VERIFIED) | Proof effort per parser; most library iterators lack functional contracts (DOCUMENTED UPSTREAM) |
| Virtual network devices (later) | Nothing (VERIFIED) | `ioctl` allows six commands, none for TUN or TAP; `socket` refuses netlink, packet and raw sockets; opening special files is outside the model's guarantees ("No guarantee survives opening a special file", `rattle/library/std/src/os/linux.rt:22`) |
| Privilege drop and sandboxing | `landlock_*`, `prctl_set_no_new_privs`, `prctl_set_dumpable` (VERIFIED) | `setuid` family, `seccomp`, `unshare`, `setns`, `mlock`, `setrlimit` refused |

Bottom line for Aegis, from the evidence above: a blocking or `epoll`-driven UDP and TCP daemon can be written today in unconfined Rattle code with memory safety and panic freedom proved, and with verified pure parsers and state machines underneath. Three things block a complete Aegis: cryptography (absent, and constant time is undefinable in the current logic), virtual network devices (the system call policy forbids every path), and high-throughput I/O (`sendmmsg`, `recvmmsg` and `io_uring` are unavailable). Each of the three requires either a change to the trusted system call policy in `rattle/logic/linux` or the use of FFI with its loss of the end-to-end theorem.

## Open questions (UNKNOWN items)

1. UNKNOWN: whether any source-level construct reaches the MIR operations `Sha256Rounds` and `Sha256Schedule`. None was found in the lowering or the library; the front end written in AnTT under `rattle/reference` was not searched.
2. UNKNOWN: whether the proofs of the networking modules check at this commit. Proof files exist and the modules are not listed as unproved, but nothing was built or checked.
3. UNKNOWN: how much proof work a new system call costs in practice (for example `sendmmsg` or a TUN `ioctl`), beyond the documented steps in `rattle/logic/linux/calls/src/Calls.antt:4-8`. The x86 and Linux model that the table is copied from was not read for this file.
4. UNKNOWN: what it would take to add `io_uring` or a TUN `ioctl` to the machine model. Upstream lists `io_uring` and "most of `ioctl`" among the calls that the model neither carries out nor fails (`x86-model/x86-user/docs/COVERAGE.md:31-34`); the model's code was not read for this file.
5. UNKNOWN: the argument tests for `sendmsg` and `recvmsg` (the vectored rows in `rattle/logic/linux/calls/src/Vectored.antt` and `Messages.antt` were not read), and whether a received message's flags, such as truncation, can be observed at all. Upstream says "no contract says what address size or flags were received" (`rattle/library/std/README.md:110`).
6. UNKNOWN: whether code compiled from Rattle is constant time in practice for a given function. No tool or statement in the tree addresses it.
7. UNKNOWN: why 120 folders in `rattle/third_party` carry licenses with no ported file, in particular `sha2`, `cipher`, `smoltcp`, `tokio`, `rustix` and `hickory-resolver`.
8. UNKNOWN: run-time performance of the socket path and of the default heap under network load. Upstream gives heap measurements only for allocation patterns (`rattle/library/heap/README.md`, section "Limits").
