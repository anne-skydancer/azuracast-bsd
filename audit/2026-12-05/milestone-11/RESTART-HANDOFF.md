# M11 administrator maintenance checkpoint

Safe to interrupt build-bsd after this checkpoint. The private SFTPGo and Centrifugo builds completed; no qualification servers were started. The existing UID's metadata-only process census contains only the checkpoint/SSH shell and ps, with no Go/compiler, PHP/FPM, Nginx, Rust engine, Icecast, FFmpeg, PostgreSQL, Valkey, SFTPGo or Centrifugo processes remaining.

The native audit, exact source pins, upstream advisory responses, build commands/module identities and binary hashes are committed on `milestone11/native-distribution`. Large downloaded archives, source trees, Go module/build caches and candidate binaries remain under `/home/anne/.cache/azuracast-qualification/application/milestone11`. Preserve that directory, the authoritative repository and all earlier qualification/evidence directories. Do not copy it into a production installation.

Accepted M1–M10 source/evidence and the preexisting Broadcast .gitignore line-ending state are unchanged. M9 fixture directories and mounts have not been modified or removed; the administrator retains their lifecycle ownership.

M11 is not complete. The builds are unprivileged source candidates, not Poudriere-produced or installed-qualified packages. The first SFTPGo build completed, but its version probe used the historical `version` subcommand; the probe was corrected to `--version` and the successful cached invocation recorded. No cold-build/byte-for-byte reproducibility claim is made. Centrifugo source/build metadata and actual CLI version stamping still require review.

After administrator maintenance: verify the same UID and checkout/HEAD, private artifact hashes, required IPC/network/mount access as administrator-provided, Poudriere 3.4.8 and the exact quota/nested-jail contract. Package construction remains administrator-controlled. Do not invoke privileged Poudriere/jail/package operations through the unprivileged account or infer added privileges. Prepare reviewed port/build inputs and explicit administrator batches, then resume dependency closure/security applicability, package construction and installed qualification. A separate disposable installation jail is still required; none is assumed ready.

Retain PHP/Symfony, Rust, future standard Lua 5.4, mandatory SFTPGo and required Centrifugo parity. Go is build-time only. No new Go orchestration/interpreter, Rust ports, production deployment, Lua or M12 work is authorized.
