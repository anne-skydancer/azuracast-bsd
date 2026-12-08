# Service readiness warning repair — 8 December 2026

The shared ServiceLifecycleStatus Vue component declared an optional Boolean `ready` prop without a default. Vue coerces an omitted Boolean prop to false. Both the shared-services list and station Icecast panel omit this prop because they have no control-readiness measurement. The component therefore emitted a failed-control-interface warning without a failed check.

The component now defaults readiness to null, reports unchecked readiness explicitly, and retains the existing warning for an explicit false result. Process state, dependency authentication results, and backend readiness checks are unchanged. Shared service wording no longer calls every process a broadcaster.

Native regression test compiles the actual SFC using the existing Vue compiler, executes Vue SSR prop resolution and rendering, and reproduces the original warning before testing omitted, undefined, null, false and true readiness. Five non-alive lifecycle phases are also covered. All passed. Translation is an identity fixture; Vue and its prop handling are real. This is a display contract repair, not new service health probing.

Reproduction command:
```
/home/anne/.cache/azuracast-qualification/application/milestone11/frontend-remediation.3EZG8diq/bin/node /repos/azuracast-bsd/tests/NativeDistribution/service_readiness.mjs /home/anne/.cache/azuracast-qualification/application/milestone11/service-readiness.ua1vieun/project /repos/azuracast-bsd/frontend/components/Common/ServiceLifecycleStatus.vue
```

Frontend artifact: existing accepted frontend-remediation source and locked node_modules copied into a separate private project, with ONLY this component replaced. Node v24.23.0, native Vite production build exit0 (1.85 seconds). No dependency download or install. Full Vite output 252 files; all manifest file/import/CSS references validated. Hash changes propagate across importing JavaScript chunks; only the Vite manifest changes under an existing filename.

Private native evidence/artifacts:
`/home/anne/.cache/azuracast-qualification/application/milestone11/service-readiness.ua1vieun`

- assets.tar.gz SHA256 d901f2b8e60fe9c490215e154a6826e13883b3fa5cbe4a6c80fa6a86c31c1262
- reviewed-inputs.tar SHA256 e79b7bb4998405dc453e1f2c411a80339d90c2872720166e7d8114c14c376990
- install.py SHA256 367a8d41021f997e1b46243b896f95b1e0876dea1eea7ef650db20276514205c

Installed-target read-only comparison: all252 old assets regular, root-owned, nonwritable, single-link and byte-identical to frozen original artifact. No mismatch. The administrator job repeats this immediately before mutation, preserves old assets and the original manifest, stages new hash-named assets first and atomically switches the manifest last. If a post-switch assertion fails it restores the prior manifest. No service restart, package reinstall, database mutation, media operation, proxy/DNS change or privilege expansion. Job exports a bounded receipt into build-bsd /repos; unknown error text remains root-private. User authentication is still required; no installed mutation has occurred at preparation time.

Existing package identity stays unchanged; this is a documented static-asset hotfix. Package payload checks will reflect the manifest delta and additional frontend assets until incorporated in a subsequent package. Existing source optional-directory fixes are not bundled into this frontend update.
