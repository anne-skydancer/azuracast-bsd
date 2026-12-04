# Icecast dependency patch

`icecast-2.5.0-admin-listener-locks.patch` releases the two listener read locks
acquired while serializing an administrative client connection. Native shutdown
qualification with connected listeners reproduced a hang in
`__listensocket_free`, reached from `fserve_shutdown`; an unmodified debug build
and LLDB established the missing releases before this repair.

Source: https://downloads.xiph.org/releases/icecast/icecast-2.5.0.tar.gz
SHA-256: `d9aa07c7429aec19d950ff6fd425c371f77158cd34ff220fc191b2c186c67c7a`.
The patch applies to Icecast's existing GPL-licensed source and adds no dependency.

Reproduce the private, unprivileged dependency build with
`python3.12 tests/ApplicationLifecycle/build_icecast.py "$HOME/.cache/azuracast-qualification/application"`.
The script verifies the archive, refuses unrelated source changes, records build
flags and binary hashes, and performs no system installation. Distributing this
repair in the production FreeBSD package remains a packaging decision after 5D.
