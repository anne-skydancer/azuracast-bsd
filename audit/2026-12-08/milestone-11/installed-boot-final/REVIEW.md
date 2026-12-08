# Installed initialized-system continuation — PASS

The remaining native configuration, queue/history, log rotation, actual jail shutdown/startup and postboot broadcasting checks passed on 8 December2026. No reinstall, bootstrap replay, fixture recreation, source update or station-start replay occurred in this run. The installed qualification jail remains running. No production service or infrastructure configuration was changed.

## Exact execution and source

- Root attempt: `/root/m11-installed-boot-launch.2HFVxLIt`.
- Frozen qualification: `13780520028ffc63ddad367ffa3b62177ffa2782`; committed frozen handoff: `bf00a1e29b32990c61dea5e5883ae47ab8e72e9a`.
- Installed package payload remains `dae587a367e56479aba2202de0fb7312b9dd08ab` with exactly the previously applied two-file station/proxy repair from `31616223bdb5602f47707e071496674cac176d2e`. This is a qualified installed delta, not a claim that the old package archive includes the repair.
- Host launcher SHA256: `12f3d320f09e19277c4b1e221b7fd39ca102cf0beb5b5a278ba1761e02efd510`.
- Curated archive SHA256: `04babc9169a697fce05bd0548acca1902716d21de3d205fafc46dca45c8f96b2`; verified directly on build-bsd and after retrieval to Windows. Original root-private evidence and every prior attempt/once marker remain intact.
- Jail inputs: `/var/tmp/m11-final-inputs.aIucWqy9`; jail evidence: `/var/tmp/m11-final-evidence.4Y6GgXAg`. Exact command arguments, identities, exit codes and durations are in `native/commands.jsonl`; root orchestration is the pinned `diagnostics/installed-boot.py`. These are execution records, not an instruction to replay against the initialized system.

## Results

| Check | Result |
|---|---|
| Original protected files and five application tables | All fingerprints unchanged |
| Storage configuration | All sixteen source-defined records and every configuration field match; usage recorded separately |
| Persisted queue/feedback/history | Real engine claims and attributed playback retained; new history after boot |
| Application log rotation and forced owned newsyslog rotation | Both exit0; readiness remains successful |
| Actual named jail shutdown | exit0,4.486s |
| Actual named jail startup | exit0,1.460s; JID24 becomes60, same name/root |
| Postboot shared application/dependency readiness | exit0; required PHP/web/worker/SFTPGo/Centrifugo components and dependencies ready |
| Host rc.conf and named jail configuration | Exact before/after hashes unchanged |

All four installed-client listeners decoded24.0 sample-seconds:

| Station | Protocol | Transitions | Silent0.5s windows | Foreign library tones |
|---|---|---:|---:|---|
|4|MP3|2|0|None|
|4|HLS|1|0|None|
|5|MP3|2|0|None|
|5|HLS|5|0|None|

Original frequency, transition, silence and attribution assertions remain. Public now-playing was online and matched each station's media. Maximum persisted history ID advanced1091→1104 for station4 and1092→1103 for station5. Both stations had105 retained feedback receipts at the final observation; queue records and engine claim keys were checked. This does not establish a queue/resource plateau.

Both HLS master/media/segment readiness checks succeeded on the first attempt. HLS clients decoded buffered24-second audio in approximately14.12 wall seconds; MP3 clients took23.87–23.96 seconds. Decoded duration is not acoustic elapsed time. The shutdown/startup command durations are not an end-to-end acoustic outage measurement; no continuous pre/postboot listener was recorded here.

## Root defects and repairs

1. Native generated station nginx configuration referenced the existing proxy_params template, which bootstrap did not install. The accepted narrow renderer repair installs that template atomically; azuractl retry also re-establishes the station nginx fragment after a failed first activation. Both station starts subsequently passed.
2. HLS decoders were launched before media/segment publication. The harness now waits for bounded actual master/media/TS readiness, preserving all decoder assertions. Earlier40-second audible evidence is retained separately.
3. The preservation harness hashed mutable storage_used together with configuration. The shared preservation action now separates this counter, as it already does playlist progress. Sixteen expected configuration records were independently reconstructed from schema, production entity defaults and fixture constructors: their hash exactly matches the exported installed configuration. The current and postboot configurations are checked against this source-defined expectation, never adopted from observed values. All credential/path/quota/mount/identity fields are still checked. Native denied-mutation regression tests passed. Historical full-table hashes and failed comparison evidence remain; exact historical counter values are not claimed. The unsuccessful counter-preimage search is superseded and is not part of this run.

## Dependencies and qualification limits

Normal installed paths on FreeBSD15.1-RELEASE-p8/amd64. Preserved installation inventory: PHP8.5.13_1, PostgreSQL18.7 runtime2 candidate, Valkey9.2.1, nginx1.30.8_5,3, FFmpeg9.0.2_5,1, patched Icecast2.5.0_2,1, SFTPGo2.7.6_3, Centrifugo6.10.4. Exact native executable SHA256 values, all installed package versions, archive manifests and base/upgrade package hashes are retained under `prior-installation`. No private ICU relocation or loader adapter is part of the installed runtime.

This completes the authorized initialized-system continuation. It does not establish full M11 or release-candidate acceptance. The original forced package upgrade/base replacement phase was not executed: the later explicit no-reinstall/preserve-initialized-system instruction was respected. Package transactions, rollback and incorporation of the two applied source deltas into a fresh distributable remain a separate review decision. Optional web bootstrap was not introduced. Centrifugo readiness passed; broader feature parity is not implied by its process readiness.

Carry forward accepted recording, bounded PCM preparation, hard-NFS kernel stalls, external storage compatibility, representative music/mixed codecs, temporal/resource/capacity/security and final endurance/release gates. No architectural expansion, Lua, production deployment or Git push occurred. No further administrator action is requested now; stop for review.
