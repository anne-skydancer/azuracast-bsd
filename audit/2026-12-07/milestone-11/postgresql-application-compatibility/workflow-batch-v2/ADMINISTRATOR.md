# Administrator workflow/recovery batch v2 — fixture refresh repair

Fresh and upgrade schema/ORM/setup phases passed within their documented scope. Workflow attempt1 failed before queue checks because its station inverse collection was not refreshed. V2 explicitly refreshes/requeries persisted playlist state and reloads associations before scheduling, following the accepted test practice. V1 files/evidence and all existing assertions remain preserved. This next batch uses the existing installed 75-package profile and fixture identity. It exercises actual scheduler/next-song/feedback methods with synthetic metadata, parallel PHP processes, duplicate/foreign IDs, bounded reconciliation and native database readiness probes. It performs a controlled stop/start of its owned private PostgreSQL server and recovers a COPY of the actual earlier failed setup checkpoint. Original checkpoint file hashes must remain identical. No system services are enabled, no package is installed and no application code is changed.

The original fresh/upgrade assertions and baselines remain preserved. The new workflow harness is prepared and syntax/guard/protocol-smoke checked; it has not yet been executed in the target. It is application-command qualification, not HTTP middleware, audible playback, SCRAM password authentication, PostgreSQL crash/power-loss testing or complete native bootstrap. Cache is the established disabled-Redis/filesystem fixture profile. A new PHP process verifies database recovery; automatic in-process transaction retry is not claimed. SQL, lock and worker/process bounds apply. See README.md and inputs-and-checks.json.

Paste this in zsh on Gatekeeper. One administrator authentication covers staging, target execution and readable evidence handoff. Original root evidence and permissions are preserved. If the run fails, return its output and do not rerun/delete state blindly.

```zsh
doas "$(command -v zsh)" -s <<'HOST'
set -eu
source=/jails/build-bsd/repos/azuracast-bsd/build/qualification/m11-pg-application/administrator-workflows-v2.sh
target=$(mktemp /jails/azuracast-test/var/tmp/m11-pg-workflow-script.XXXXXXXX)
install -o root -g wheel -m 0500 "$source" "$target"
[[ "$(sha256 -q "$target")" == f5cd8064675201b7071e931ef0301d5a4d6451528320859f800004b133fe737d ]]
log=$(mktemp /tmp/m11-pg-workflow-output.XXXXXXXX)
set +e
jexec azuracast-test /bin/sh "/var/tmp/${target:t}" run 2>&1 | tee "$log"
result=${pipestatus[1]}
set -e
evidence=$(sed -n 's/^Evidence: //p' "$log")
[[ "$evidence" =~ '^/var/tmp/m11-pg-app-resume\.[[:alnum:]]{8}$' ]] || {
    print -u2 "No valid evidence path returned. Output retained at $log"
    exit 1
}
destination="/jails/build-bsd/repos/${evidence:t}.tar.gz"
[[ ! -e "$destination" && ! -L "$destination" ]]
install -o root -g wheel -m 0644 "/jails/azuracast-test${evidence}.tar.gz" "$destination"
sha256 "$destination"
print "Build-bsd evidence: /repos/${evidence:t}.tar.gz"
print "Qualification exit: $result"
exit "$result"
HOST
```
