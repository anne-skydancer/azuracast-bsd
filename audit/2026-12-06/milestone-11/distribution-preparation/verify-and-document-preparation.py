from pathlib import Path
import subprocess,hashlib,json,tarfile,shutil
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11'
a=r/'audit/2026-12-06/milestone-11/distribution-preparation';a.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
bundle=json.loads((c/'runtime-overlay-bundle.json').read_text());source=json.loads((c/'application-source-inputs.json').read_text())
overlay=r/'build/ports/m11-runtime-overlay'
assert sha(Path(bundle['archive']))==bundle['sha256']
with tarfile.open(bundle['archive']) as t:
 assert sorted(x.name for x in t)==sorted(bundle['files'])
 for member in t:
  assert member.isfile() and member.uid==member.gid==0 and member.mode==0o644
  assert hashlib.sha256(t.extractfile(member).read()).hexdigest()==bundle['files'][member.name]==sha(overlay/member.name)
old=r/'build/ports/m11-overlay/audio/icecast-azuracast';new=overlay/'audio/icecast-azuracast'
assert {str(p.relative_to(old)):sha(p) for p in old.rglob('*') if p.is_file()}=={str(p.relative_to(new)):sha(p) for p in new.rglob('*') if p.is_file()}
assert sha(Path(source['archive']))==source['sha256']
with tarfile.open(source['archive']) as t:
 assert len(t.getmembers())==len(source['files'])==1819
 for member in t:
  name=member.name.split('/',1)[1]
  assert member.isfile() and member.uid==member.gid==0
  assert hashlib.sha256(t.extractfile(member).read()).hexdigest()==source['files'][name]['sha256']
  assert Path(name).parts[0]!='vendor' and not any(part in ('node_modules','target','.git','audit','tests') for part in Path(name).parts)
script=r/'build/ports/m11-administrator-runtime.sh';checks={}
for key,args,expected in [('shell_syntax',['/bin/sh','-n',str(script)],0),('help',['/bin/sh',str(script),'--help'],0),('unprivileged_execution_denied',['/bin/sh',str(script)],1)]:
 p=subprocess.run(args,capture_output=True,text=True);assert p.returncode==expected,(key,p.stdout,p.stderr)
 if key=='unprivileged_execution_denied':assert 'Administrator execution is required.' in p.stderr
 checks[key]={'command':args,'exit_status':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
for name in ['runtime-overlay-bundle.json','application-source-inputs.json','centrifugo-port-source-inputs.json','runtime-port-metadata.json']:
 shutil.copyfile(c/name,a/name)
recipes={'review-prerequisites.py':'review-prerequisites.py','runtime-metadata.py':'runtime-metadata.py','centrifugo-port-sources.py':'centrifugo-port-sources.py','prepare-runtime-components.py':'prepare-runtime-components.py','application-source-inputs.py':'application-source-inputs.py'}
for name,target in recipes.items():
 p=c/name
 if p.exists():shutil.copyfile(p,a/target)
checks.update({'runtime_archive_and_every_member_verified':True,'icecast_port_identical_to_first_overlay':True,'source_archive_and_all_1819_members_verified':True,'administrator_script_sha256':sha(script),'dependency_evidence_archive_sha256':sha(Path('/repos/m11-prerequisites-evidence.tar.gz')),'packages_built_or_installed':False,'services_modified':False,'privileges_elevated':False,'pushed':False})
(a/'preparation-checks.json').write_text(json.dumps(checks,indent=2)+'\n')
(r/'audit/2026-12-06/milestone-11/installed-cli/PREREQUISITES-EVIDENCE-REVIEW.md').write_text('''# M11 installed prerequisite evidence review — 6 December 2026

Dependency prerequisite installation is verified. This is not complete installed application or CLI bootstrap qualification.

The archive was read directly by the ordinary build account inside build-bsd: `/repos/m11-prerequisites-evidence.tar.gz`, 41,214,812 bytes, SHA-256 `5c813507b309c0c7cb1abe2f5a19a7ca592f6fd7b7520b0d55724e44369386aa`.

`evidence-review-v2/review.json` records all 14 successful checks and original text records. Both administrator batches report exit zero. The installed inventory exactly matches all 26 frozen name/version/origin identities, both archive ledgers match, all 26 staged package hashes match, and the archived pkg-static executable matches the expected SHA-256 and pkg 2.9.4. Package service handling and repository automatic updates were disabled. Command availability records agree before/after.

Every nonmeasurement process retains its PID, UID and command. Review v1 initially compared raw process files byte-for-byte; only the measuring `ps` PID changed. V2 corrects that review assumption, preserves both original snapshots and leaves all accepted application regression assertions intact. Three syslogd processes were already present before installation. Snapshot equality does not prove that no transient process existed between observations.

Original evidence remains at `/root/m11-cli-qualification.TEuPCAjS`, `/root/m11-cli-qualification.pRf216SX` and host `/root/azuracast-test-m11-host.jfIbSpA4`. Their archived root ownership and private modes were verified; original permissions were not changed. Review parsed regular archive members in memory and copied bounded text only. No archived executable was run and no privileged extraction was performed.

The host record confirms azuracast-test JID24, `/jails/azuracast-test`, VNET and independent SysV IPC, with its package repository mounted read-only. FreeBSD 15.1-RELEASE-p8/amd64 is recorded. An empty jls ip4.addr is expected with VNET; 10.8.0.101 remains administrator-reported until interface observation. Reserved ports remain 0–1023. A safe installed HTTP/TLS binding arrangement still requires qualification; no jail policy was changed.

Quiet pkg checks are represented by the batch final status; individual check statuses were not separately captured. Installed SFTPGo and its package account do not demonstrate application-managed authentication, storage isolation or bulk-transfer readiness. Actual bootstrap, service startup, TLS, boot, upgrade/rollback and mandatory SFTP qualification remain open.
''')
(a/'README.md').write_text('''# M11 remaining distribution preparation — 6 December 2026

Authoritative source checkpoint: `2e531489a26d04d0ecad334f8b2b9f1d07d918e7`, branch milestone11/native-distribution. Shared bootstrap core qualification remains at `d6fe04f042c88dc5c97b941fa1b958a9be4b2ab7`; accepted M1–M10 evidence is unchanged. M11 remains in progress.

## Prepared inputs

`build/ports/m11-runtime-overlay/runtime-origins` selects 35 runtime roots against ports `a30068d7f5bed23d68a3fdf398fa4cae82498cdc`, Poudriere 3.4.8 and FreeBSD 15.1-RELEASE-p8/amd64. Native make-variable queries returned no IGNORE/BROKEN conditions for all roots. `runtime-inputs.json` records effective options, dependencies and the provider for every Composer-required PHP extension. These are source metadata checks, not successful builds.

The accepted patched Icecast port was copied byte-for-byte. The new Centrifugo binary port uses v6.10.4 / `92e02bd5ef29d2684f41c40e9e5bd8cac2865575`. All 559 files in the published module zip matched the preserved commit source. Its build recipe uses upstream's actual internal/build Version and ReleaseTime fields, checks go.mod/go.sum identity and rejects an unstamped 0.0.0 executable after build. No new lifecycle owner or Go runtime service is added. Go 1.27 is a build dependency. Full native Centrifugo parity remains unqualified.

The second set is deliberately separate from accepted m11deps packages. Candidate deviations require review and focused native qualification: Valkey 9.2.1 versus accepted 9.1.3_1; nginx 1.30.8_5,3 versus 1.30.8_1,3; FFmpeg 9.0.2_5,1 nox11 with LAME/OPUS/VORBIS enabled. PHP remains 8.5.13_1 and PostgreSQL18 remains18.7. No candidate replaces an accepted dependency baseline merely by being selected for construction. Vulnerability assessment and dependency/security gates remain mandatory; no build audit bypass is supplied.

The deterministic runtime overlay archive is recorded in runtime-overlay-bundle.json. A separate deterministic application **source-only** archive contains 1,819 members from the exact committed checkpoint; its hash and complete member ledger are in application-source-inputs.json. It excludes vendor, tests/evidence, private runtime state, caches, Git history and Docker utilities. Existing .gitinfo metadata is generated for the application's established Version reader. This is not a complete installation payload: vendor, frontend assets, engine/helper executables and installation manifests still require reproducible construction. Engine sources and daemon helper remain unchanged from accepted M10 receiving revision552507d786a666011aab35f4f50504243ad15298.

## Execution order and outstanding gates

1. Administrator-controlled runtime candidate build, using the separate handoff below; preserve actual manifests, options, vulnerability outcomes, hashes and logs. No installation into either jail is requested by this batch.
2. Complete source-based application, locked production Composer vendor/frontend, engine and helper package payloads. Node source pin is24.14.0. Verify build-tool availability and offline/pinned dependency inputs; do not ship the private qualification vendor tree.
3. Finish concrete CLI provisioning and bindings: trusted service identities/ownership, local PostgreSQL/Valkey, generated service configuration, validated readiness and interrupted-install recovery. Existing core tests inject these infrastructure operations; they do not prove installed implementations exist.
4. Prepare an exact, administrator-reviewed installed-package batch in azuracast-test, then qualify actual CLI bootstrap, installed services and startup/shutdown/boot. Resolve privileged-port handling explicitly without granting PHP root access or introducing another lifecycle owner.
5. Qualify mandatory SFTPGo application authentication/permissions, independent/shared storage, recursive bulk uploads, interrupted/resumed transfers, completed-file discovery, foreign-station denial and missing-mount protection. Complete configuration, TLS/reverse-proxy, upgrade, rollback, recovery and log-rotation tests.
6. Only after shared and actual CLI qualification, introduce the optional temporary web interface: detected display offers CLI/default or web; web selection publishes URL/port and exits the CLI. Headless defaults to CLI. No GUI is implemented or launched by this preparation.

No package construction/installation, running-service change, privilege escalation, production modification or Git push was performed. No M12 or Lua work began. Accepted storage, lifecycle, audio and endurance limitations remain in force.
''')
(a/'ADMINISTRATOR-RUNTIME-BUILD.md').write_text('''# M11 candidate runtime build handoff

This batch constructs candidates only, inside build-bsd. It does not install or activate anything. It does not complete the application distribution. Preserve the existing m11deps overlay, repository and installed evidence unchanged.

Prerequisites: administrator-controlled Poudriere3.4.8; existing freebsd151-amd64 jail; unchanged default ports commit a30068d7f5bed23d68a3fdf398fa4cae82498cdc. Review candidate deviations and outstanding qualification in README.md before execution. If any input, directory or set already exists unexpectedly, stop and inspect rather than delete or overwrite it.

Source script: `/repos/azuracast-bsd/build/ports/m11-administrator-runtime.sh`.
Script SHA-256: `'''+sha(script)+'''`.

Frozen overlay input: `/home/anne/.cache/azuracast-qualification/application/milestone11/m11-runtime-overlay-v1.tar.gz`.
SHA-256: `68acfb13750df0dc88f4c5ad9f447ec0c50041e86e80e0254fb70ac027cfbd93` (11,126 bytes).

Review the script, verify its hash, and copy it into an administrator-owned location before execution. For example, inside build-bsd as administrator:

```sh
sha256 /repos/azuracast-bsd/build/ports/m11-administrator-runtime.sh
install -o root -g wheel -m 0500 /repos/azuracast-bsd/build/ports/m11-administrator-runtime.sh /root/m11-administrator-runtime.sh
sha256 /root/m11-administrator-runtime.sh
/bin/sh /root/m11-administrator-runtime.sh
```

The script freezes and hash-checks the overlay under root-owned m11-inputs, creates only the new azuracastm11runtime overlay and set-specific configuration, then invokes Poudriere bulk with `-z m11runtime -J 2:1 -t`. The set is `/usr/local/poudriere/data/packages/freebsd151-amd64-default-m11runtime`. No vulnerability-audit bypass is used. It refuses to overwrite an existing overlay, configuration, frozen archive or candidate repository; an interrupted build requires a reviewed resume procedure.

Report queued/built/failed/skipped counts, full log path, repository path, effective options, audit outcomes, dependency versions and any deviation. Retain all failed-build evidence. Candidate packages are not yet authorized for installation into azuracast-test; a complete reviewed package closure and installed-test batch will follow. Do not install anything into build-bsd.

Only shell syntax, help and rejection of the ordinary build account were exercised by engineering. Poudriere construction has not been executed by engineering.
''')
subprocess.run(['git','diff','--check'],cwd=r,check=True)
print(json.dumps({'checks':checks,'audit':str(a),'source_archive_sha256':source['sha256']},indent=2))
