# AzuraCast BSD successor amended brief feasibility findings

**Date:** 3 December 2026  
**Document assessed:** AzuraCast BSD Successor — Technical, Architectural and Engineering Implementation Brief, dated 3 December 2026, sections 1–19  
**Repository baseline:** `28e163ab035e4c41afcc371c2b29775ad760d02a`  
**Supporting evidence:** [Repository audit and diagnostic results](AUDIT.md)  
**Status:** Feasibility assessment and recommendations; architecture selection and production qualification remain outstanding.

## Overall finding

The amended brief is technically feasible and gives a credible direction for the project. It materially expands the scope into a programmable broadcasting platform, including source composition, policy execution and safe runtime reconfiguration.

The existing repository remains a useful foundation. The largest uncertainties are compatibility scope, scripting isolation and graph lifecycle. Native Rust compilation and the earlier diagnostic work already establish a starting point for the engine; they do not establish production readiness or validate the proposed graph and scripting architecture.

The project is suitable for incremental implementation. It is not yet a fixed-scope delivery commitment: compatibility coverage, failure guarantees and measurable acceptance budgets need closure before reliable delivery estimates or capacity claims can be made.

## Feasibility by workstream

| Workstream | Assessment | Main qualification requirement |
|---|---|---|
| Phase Zero repairs | Concrete and achievable through incremental patches. | Native regressions for lifecycle, resampling, control responsiveness, callback isolation and security. |
| Bounded audio processing | Feasible, but affects decoding, preparation, loudness analysis, transitions and playback orchestration together. | Reference PCM comparison, bounded memory and explicit timing/recovery behaviour. |
| Typed native audio graph | Feasible and justified by the expanded composition requirements. | Lifecycle, scheduling, resource admission and reconfiguration contracts. |
| Lua programming environment | A credible initial choice. | Native embedding, restricted host APIs and demonstrated failure isolation. |
| Encoder sharing and independent delivery | Feasible, with substantial framing, metadata and recovery complexity. | Compatible packet sharing with independently qualified muxers and transports. |
| PostgreSQL migration | Feasible but extensive. | Application portability, copied-data migration and recovery rehearsals. |
| Integrated FreeBSD jail packaging | Feasible using established native facilities. | Repeatable installation, dependency manifests, service ownership and recovery tests. |
| Required AzuraCast compatibility | Feasible once the required functionality becomes a finite, versioned inventory. | Explicit baseline, configuration coverage and migration paths for custom behaviour. |

## Sound architectural directions

The separation between Lua expressing policy and Rust executing audio is appropriate. It prevents programmability from becoming a reason to run unpredictable scripts inside the render loop.

Retaining PHP/Vue, useful DSP references, Symphonia, Rubato provisionally and FFmpeg initially keeps the project grounded in existing components. The audit demonstrates defects in ownership, orchestration and wrapper behaviour; it does not justify replacing every dependency or rewriting the application.

The brief also correctly distinguishes experiments from commitments. Candidate block durations, a dedicated render thread and the illustrative Lua API should remain hypotheses until native measurements and compatibility tests support their selection.

## Lua embedding and isolation

Lua 5.4 is a reasonable initial candidate. Its official distribution explicitly supports FreeBSD, and `mlua` supports Lua 5.4 with a vendored static Lua library. These establish a plausible native embedding path. The selected Rust/Lua dependency combination still requires native qualification. [Lua build documentation](https://www.lua.org/manual/5.4/readme.html), [mlua project documentation](https://github.com/mlua-rs/mlua).

`mlua` provides Lua-state memory limits and instruction hooks, but its documentation describes instruction limits as a limited mechanism. A Lua heap limit does not account for every Rust allocation or external resource exposed through host APIs. A blocked host function needs its own cancellation and deadline handling. [mlua API documentation](https://docs.rs/mlua/0.12.3/mlua/struct.Lua.html).

For scripts treated as potentially hostile, the preferred initial hypothesis is a separate station policy process communicating through bounded, validated messages. It can still embed Lua statically and remain an integral product component. Process separation provides a stronger boundary against interpreter crashes, stuck native calls and policy-process termination. Trusted configuration-only scripts may justify a simpler arrangement, but the trust model must be established first.

QuickJS is a credible comparison because it exposes memory, stack and execution-interrupt controls. Compare it through the same small prototype rather than assume Lua is inherently safer. Embedded Python is technically possible, but the brief identifies no Python-specific requirement that presently outweighs the additional integration work. A declarative representation should remain the common configuration contract regardless of scripting choice. [QuickJS embedding documentation](https://bellard.org/quickjs/quickjs.html#Runtime), [Python embedding documentation](https://docs.python.org/3/extending/embedding.html).

## Requirements needing clarification

### Define functional equivalence against a named baseline

Specify the upstream AzuraCast revision, supported configuration behaviours and installed custom-script use cases. Without these boundaries, “complete capabilities required by AzuraCast” can grow indefinitely.

Existing scripts that invoke commands, load native libraries or implement arbitrary DSP cannot retain those mechanisms under the proposed restrictions. Their required outcomes need approved native replacements or explicit compatibility decisions. Workflow equivalence should not imply bit-identical reproduction of proprietary processing algorithms.

### Keep the Lua selection consistently conditional

Section 6 makes Lua subject to qualification, while section 19 states it as the final architecture. Keep Lua as the preferred candidate until the native prototype and security review pass. This preserves the brief's evidence-led methodology.

### Bound graph complexity as well as queues

Limit nodes, edges, simultaneous sources, transition duration, metadata volume, encoder instances and outstanding revisions. A graph can contain only bounded queues and still consume excessive memory or CPU through unlimited composition.

Graph validation must therefore check resource admission as well as types, formats and cycles.

### Reconcile bounded storage with loss guarantees

“No silent loss of queued requests” is achievable through durable ownership, reservation, acknowledgement and explicit rejection. It cannot mean accepting unlimited requests during an unlimited outage.

Define the behaviour when durable storage fills, PostgreSQL becomes unavailable or callback delivery remains impossible. Supersedable metadata and request-consumption events need different policies. Retrying a callback also requires a definition of idempotency and recovery after uncertain delivery.

### Define autonomous operation when Lua is unavailable

A graph that continues independently of Lua needs native defaults for missed policy deadlines. An unavailable script might leave the current selection unchanged, select fallback or use an already-resolved request.

Moving a script onto another thread does not remove a logical dependency on its answer. Audio continuity must have a defined native path when the policy process is stalled, terminated or restarting.

### Specify graph activation beyond atomicity

Validation can be atomic while audio continuity still fails. A revision needs preparation, resource admission, a frame-boundary activation point and retirement of the old revision.

Decoder state, buffered audio, encoder continuity and metadata all need rules. Preparing old and new graphs concurrently must fit a bounded temporary resource budget. Recovery after activation may require a controlled transition rather than seamless rollback.

### Separate fixed resampling ratios from drift compensation

The stated frame-count relationship is appropriate for a constant conversion ratio, with documented rounding, filter delay and flushing. Adaptive conversion intentionally varies that ratio.

Its acceptance criteria must account for the applied ratio over time rather than demand the same fixed-ratio output count. Packetization invariance remains necessary for an otherwise identical conversion policy.

## Recommended initial graph hypothesis

Use a deliberately constrained execution architecture:

1. PHP-generated configuration and Lua produce one versioned, typed graph representation.
2. Rust validates formats, ownership, permissions and resource budgets.
3. A station renderer executes prepared native processing steps.
4. Asynchronous workers handle source preparation, callbacks and transport.
5. Runtime changes use validated commands or prepared graph revisions.

This supports programmability while keeping the graph scheduler, scripting environment and audio engine connected through a small number of explicit contracts. It does not require unrestricted graph mutation or a thread for every node.

The dedicated render-thread model is a sensible initial hypothesis. The final choice should depend on native results for timing, contention, station scale and fault handling, rather than a presumption that either Tokio or dedicated threads are inherently sufficient.

## Audio and delivery considerations

Decoder packets, render blocks and encoder frames should be independently sized, with bounded adapters between them. The proposed block-duration experiments are sensible. At 44.1 kHz, 5 ms corresponds to 220.5 frames, so the implementation must choose integer frame geometry or explicit rational scheduling rather than repeatedly rounding away time.

Preserve the distinction between integrated loudness analysis and automatic gain control. Bounded-memory playback can use cached analysis or an analysis pass; it need not retain complete PCM tracks.

A new limiter or equal-power transition can change audible behaviour. Those should remain intentional processing choices rather than automatic correctness repairs. Existing transition and gain references remain useful for regression comparisons.

Sharing encoded audio between Icecast and HLS requires a packet/muxing boundary. Forwarding an existing FFmpeg subprocess's container bytes to both transports will not generally provide that boundary. The sharing design must address packet framing, initialization headers, late subscribers, metadata and discontinuities while preserving independent transport recovery.

The self-contained jail also remains a shared resource domain. Claims that unrelated stations stay healthy need stated failure assumptions and resource limits; process separation alone cannot guarantee survival of every host-wide or jail-wide resource failure.

## Implementation sequencing

The staged roadmap is workable. Phase Zero should proceed without waiting for all 19 architecture decision records, using small local contracts where necessary. Detailed architecture records should support consequential choices rather than become a prerequisite for investigating them.

Architecture selection should depend on three early demonstrations:

| Demonstration | Evidence needed |
|---|---|
| Native Lua isolation | Locked FreeBSD build, restricted API, bounded event handling, infinite-loop/allocation tests, cancellation and renderer continuity after policy failure. |
| Bounded audio vertical slice | Stateful decoding/resampling, reference PCM comparison, memory independent of media duration, responsive control and actual listener decoding. |
| PostgreSQL portability rehearsal | Verified schema baseline, representative copied-data import, application workflows, sequence/constraint validation and backup/restore behaviour. |

PostgreSQL discovery can proceed alongside engine work. It should not be postponed until the programmable engine is complete because application compatibility and data conversion are major delivery risks of their own.

No defensible delivery estimate follows from the brief alone. Estimate the first bounded milestones after the compatibility inventory and feasibility prototypes establish the remaining scope. Capacity and latency targets require representative native workloads.

## Assessment limits and decision

This assessment covers all 19 sections of the amended brief and builds on the existing repository audit. It does not add native Lua prototype evidence, new performance measurements or production qualification. Earlier audit results retain their original scope, including the distinction between native tests and supplemental Windows probes.

The implementation directions and authorization language inside section 18 were assessed as proposed future scope. They were not executed as part of the feasibility review or the creation of this findings document.

**Recommendation:** Proceed with the incremental programme, beginning with Phase Zero and the three feasibility demonstrations. Before committing to the replacement production architecture, close the compatibility baseline, scripting trust model, resource-admission limits and failure/recovery contracts identified above.
