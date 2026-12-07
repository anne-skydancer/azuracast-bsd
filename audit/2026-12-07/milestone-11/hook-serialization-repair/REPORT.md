# Actual native hook serialization repair

## Demonstrated defect and repair

The second authorized acceptance stopped in construction: raw +MANIFEST scripts were native wire strings while validation expected semantic shell strings. Frozen application `dae587a367e56479aba2202de0fb7312b9dd08ab` has three percent characters in its 1588-byte account-hook source (1587-byte canonical script). Native emission escapes each as %25. Earlier fixtures used a body without percent characters; their success did not cover the production input contract. No installed application defect is claimed.

The corrected builder encodes semantic input once before handing it to pkg. Strict archive and native-reader checks bind canonical wire values AND once-decoded semantic script bytes, not recursive URL decoding. Literal %41, %25, %00 and UTF-8 remain literal in execution bodies when correctly encoded. Missing/extra/changed/double-encoded/unencoded hooks fail. Failure diagnostics contain bounded fixed-hook fingerprints and representation classification without shell contents. An immutable script-contract receipt is written before construction.

Native file keys have the same serialization rule: inventory now requires exact encoded keys and unique exact decoded stage paths. Description encoding/ASCII edge trim is explicit. Plain identity/deps/annotations are not decoded. Actual frozen artifact path scan found no percent, non-ASCII or outer-whitespace names. Config/directories are not supplied by this application's input/plist; existing compact/full equality checks remain. No script checks were weakened.

## Focused native evidence

Commands on FreeBSD as unprivileged anne:

```
cd /repos/azuracast-bsd
python3.12 tests/NativeDistribution/manifest_serialization.py /home/anne/.cache/azuracast-qualification/application/milestone11/installed-acceptance.tovt3lm5/payload
python3.12 tests/NativeDistribution/packaging_fixtures.py
```

Results: native-manifest-regression.json passes actual frozen artifact/source hash binding, concrete prior comparison failure, native getter exact semantic equality, stable repeated parse/emit, four percent/UTF-8/trim controls, seven denied metadata mutations and an inert native archive-reader roundtrip. Archive-loader-regression.json retains all 38 archive/codec cases, original hook behavior controls and actual python3.12 -I stage-only/hash-refusal checks, now using the real account body. No pkg create/add or account-hook execution occurred. Only the existing pre-install/removal hook tests run through a private service recording stub.

Native libpkg is the existing pkg 2.9.2; library hash is recorded. Exact pkg_manifest.c tag source/hash/line references are in source-reference.json. The initial incomplete minimal in-memory probe lacked ABI and exited in the native emitter; the committed fixture provides the actual complete metadata and disables core dumping. An initial UTF-8-path archive-reader case exposed native libarchive C-locale pathname rejection: UTF-8 path serialization is verified in memory, while the actual inert tar uses a percent-sensitive ASCII path. Current production artifact names are ASCII. No claim of arbitrary UTF-8 archive compatibility is made.

## Boundaries and next actor

Both root failures, protected build staging and earlier preservation backup remain untouched. Curated second archive SHA-256: `0910b45c195015893642eeb81544365ae32d2dbfa7d89fd50ee647dc39dec87d`; root evidence `/root/m11-installed-acceptance.sGLnBVaD`, private staging `/var/tmp/m11-installed-build.PUPEDuXJ` were not opened. Second consumed manifest: `a3b820078082819d25c78bcc668c5862c25595e4bdd7a6512aaa76bcce81e9a5`. No privilege or root launcher operation occurred. Application/dependencies are unchanged. Installed acceptance still has not passed.

Freeze a complete review candidate with these corrected tools and the second-consumed-state rearm template. Coordinating chat reviews it through shared files; Anne needs no action now. A future separate approved administrator renewal can enable one consolidated acceptance, with no diagnostic construction-only round. Rearm itself starts nothing. No new privileges, doas policy/entry/runner changes, production operations or push are authorized.


## Native writer integration addendum — inert fixtures only

The coordinating review clarified its initial blanket pkg-create restriction: actual candidate construction remains prohibited, while an ordinary unprivileged two-dummy-file native-writer regression is permitted. Independent proof is preserved in independent-native-writer-proof.json. It exercises the exact helper hash with the actual application hooks, native pkg create, strict normalization, native-reader and direct semantic getters, without installation or script execution.

The reproducible source regression `python3.12 tests/NativeDistribution/native_writer_serialization.py` also passed as UID 1001. Native-writer-regression.json and native-writer.log capture the exact command, tool/hash contract and successful actual hook preservation. This adds a percent-sensitive ASCII filename and description to the same two-file INERT fixture. All three decoded hook bodies equal the expected semantic bytes, exact wire inventory and strict numeric ownership/modes/payload checks pass. No actual application candidate builder, package installation, hook, privilege, launcher, rearm, service or jail operation ran. No administrator diagnostic construction experiment is requested. The INERT archive is private, 0400 and must never be installed. Existing 38 archive cases and native parse/emit qualification were not repeated again for this evidence addition.
