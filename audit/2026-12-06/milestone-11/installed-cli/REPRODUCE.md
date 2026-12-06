# Handoff preparation reproduction (engineering account, build-bsd only)

This prepares/validates the administrator handoff. It does not install a package or execute the target-jail procedure. Use the existing native Python3.12 tooling, authoritative checkout `/repos/azuracast-bsd` and the preserved administrator repository generation recorded in package-closure.json. The inventory recipe rejects a different generation or changed frozen runtime closure instead of silently issuing a new v1 handoff.

```sh
set -eu
cd /repos/azuracast-bsd
qualification_cache=/home/anne/.cache/azuracast-qualification/application/milestone11
cp build/qualification/m11-installed-cli/administrator.sh.in "$qualification_cache/administrator-template.sh"
cp audit/2026-12-06/milestone-11/installed-cli/ADMINISTRATOR-PROCEDURE.md.in "$qualification_cache/administrator-procedure-template.md"
cp audit/2026-12-06/milestone-11/installed-cli/inventory.py "$qualification_cache/cli-qualification-inventory.py"
cp audit/2026-12-06/milestone-11/installed-cli/prepare.py "$qualification_cache/cli-qualification-prepare.py"
python3.12 "$qualification_cache/cli-qualification-inventory.py"
python3.12 "$qualification_cache/cli-qualification-prepare.py"
```

The recipe checks archive manifests/dependency versions/origins/ABI, all26 runtime-plus-pkg hashes, native shell syntax, actual denial of both administrator modes on the wrong jail, the pinned pkg-static2.9.4 binary and its isolated `-N query` response with an empty private package DB. It checks that no probe database is created. Two deterministic handoff generations must match. These checks do not claim root execution, an installation in azuracast-test, a complete application distribution, installed bootstrap/CLI qualification or actual restart/boot. No inherited milestone assertion or dependency lockfile is modified.

The administrator file-check/install procedure preserves normal package hooks and deliberately refuses to run on build-bsd. Its source guard cannot be overridden by a test flag. Do not copy the installed script into build-bsd for a privileged dry run.
