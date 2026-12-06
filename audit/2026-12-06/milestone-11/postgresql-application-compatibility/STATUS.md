# M11 PostgreSQL application compatibility — installed phase1 handoff

## Verified candidate and target prerequisites

The target preflight archive SHA-256 is 285900aa8f5b2ba075361ec5d7507a96e3ad45edb3b9e7c58319eb599e0b5d3d and matches the administrator's value. All inventory commands returned zero. azuracast-test is FreeBSD 15.1-RELEASE-p8/amd64; interface 10.8.0.101 is observed. Its 26 installed package identities match the reviewed inventory. PHP/PostgreSQL and known database/application paths are absent. Mount visibility is limited; fstab warnings are recorded without inferring host mount state. Original root-owned evidence permissions are unchanged.

The immutable runtime2 snapshot .real_1796595005 contains PostgreSQL 18.7 with server LLVM=off. The 28-root/62-package PostgreSQL/PHP closure is hash-verified. Existing package sets and synthetic comparison evidence remain preserved; no performance acceptance is inferred. Advisory dispositions remain separate.

## Prepared, not yet executed

ADMINISTRATOR-INSTALLED-PHASE1.md describes the self-contained offline batch. It refreshes the exact candidate package closure at normal installed paths and runs two isolated databases under a new unprivileged fixture identity. It reuses the real migrations, ORM, ingestion, application setup and backup/restore commands. No ICU relocation adapter, private runtime prefix or Supervisor is used. It neither enables rc services nor implements production provisioning.

Shell/PHP syntax, help, denial guards, staged class loading and archive/member checks passed. Target installation and application tests remain NOT RUN. The phase1 harness itself has not yet been executed against the installed target, so failures must be diagnosed as environment, harness or application findings from evidence rather than presumed regressions.

## Remaining compatibility qualification

Review installed phase1 results before proceeding to concurrent queue/transaction controls, feedback/reconciliation, outage/retry and controlled setup interruption/state preservation. Compare actual schema/mappings and database behavior against accepted assertions. The prior synthetic comparison is not application qualification. Runtime2 remains a candidate pending review; representative application performance is separate.

## Separate M11 installation gate

Concrete recoverable production database provisioning, installation-state integration, installed service/configuration generation, public ports/TLS, aggregate bootstrap readiness, real installed bootstrap recovery and boot qualification remain unfinished. These must connect existing commands, lifecycle facilities, dependency probes and templates without changing ownership: PostgreSQL/Valkey are OS-managed dependencies; application services use the accepted native owner. This test harness is a disposable database fixture, not a second production provisioner.

No package was installed, database contacted or service modified by engineering. No additional privileges, push, production deployment, later milestone or Lua work occurred.
