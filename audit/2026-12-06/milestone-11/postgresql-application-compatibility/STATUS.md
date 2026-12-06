# M11 PostgreSQL application compatibility — prerequisite checkpoint

## Candidate findings

No installed application compatibility result is claimed yet. The disposable azuracast-test environment requires administrator-controlled inspection and package preparation; the engineering account has no configured connection to that jail. No infrastructure database or target application database was contacted.

Prepared against authoritative source 3451e27c55455a032a6c866387c4ea833229291b. PostgreSQL application integration is implemented; the native bootstrap's concrete provisioning/service/readiness bindings are a separate unfinished M11 installation gate. They are not a prerequisite for running database compatibility tests in an explicitly administrator-prepared environment.

Verified from the immutable runtime2 snapshot `.real_1796595005`: PostgreSQL 18.7 server LLVM=off, with DOCS/LZ4/NLS/SSL/XML/ZSTD on and other recorded switches unchanged from the prepared profile. The manifest's LLVM setting is server evidence; a client's pg_config is not used to infer it. The selected PostgreSQL/PHP test closure comprises 28 roots and 62 packages. Every archive SHA-256 was recalculated inside build-bsd and matched the existing runtime2 verification ledger. `prepared-inputs.json` records exact versions, options, dependencies, hashes and source-file references. No candidate was installed by this work and no application compatibility test has run in azuracast-test.

The successful earlier synthetic comparison is preserved and hash-referenced, not reclassified as application testing. Both builds were 18.7; LLVM/JIT availability and reported compiler origin differed. Small synthetic timing differences are not a performance budget or production acceptance result. The test-only ICU relocation adapter must not be used by installed tests: use normal /usr/local binaries, libraries and ICU data with no LD_PRELOAD or private-library path substitution.

## Successful preparation checks

Native shell syntax and help checks pass; attempted preflight invocation inside build-bsd is rejected before evidence creation. The target guard accepts only a jail with hostname azuracast-test.skydancerfamily.net. These are preparation controls, not target qualification. Original package sets, source assertions and prior evidence are preserved.

## Failed or incomplete checks

All target database initialization, migration, ORM, concurrency, feedback/reconciliation and setup-recovery checks remain NOT RUN pending target preparation. No application defect has been demonstrated. Target package inventory and any existing local PostgreSQL state are currently unknown; the earlier 26-package installation evidence is not assumed to describe later changes.

## Separate installation prerequisites

Administrator-controlled target inventory is the immediate next action; see ADMINISTRATOR-PREFLIGHT.md. Review that evidence before preparing the exact offline package-installation batch. Do not initialize, replace or delete an existing cluster or application database. Subsequent controlled fixtures must use fresh private data/socket directories, TCP disabled and a non-superuser SQL application role; OS identities and writable paths must be explicitly prepared by the administrator. The PostgreSQL candidate must actually be installed at /usr/local, not privately relocated. Use the existing fresh production Composer payload and exact application source under the established testing procedure; application package/boot acceptance is separate.

A recoverable production provisioning adapter, installation-state integration, installed service/configuration generation, privilege-separated public ports/TLS, aggregate readiness and real native bootstrap recovery remain M11 implementation work. Reuse existing setup commands, lifecycle ownership, probes and templates. PostgreSQL/Valkey remain OS-owned dependencies; application services remain under the accepted native owner. No parallel provisioner, supervisor or root PHP control is introduced.

## Next milestone recommendation and boundaries

Finish this installed database/application compatibility gate before promoting runtime2 or treating it as the package baseline. Qualify real application schema/setup operations first, then transactional queue/feedback/reconciliation and controlled retry/recovery cases, following TEST-MATRIX.md. Report compatibility independently of performance, dependency advisories and complete native installation readiness. Runtime2 remains a candidate pending review. No bootstrap GUI, production deployment, additional milestone or Lua work is authorized by this qualification.
