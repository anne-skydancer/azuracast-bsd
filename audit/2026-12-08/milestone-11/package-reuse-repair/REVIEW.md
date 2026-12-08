# Actual package preparation failure and reuse repair

Run hVB5nlWr stopped before service shutdown or installation. Its actual traceback
ends with `ValueError: Unexpected device or sparse archive metadata` while
normalizing the already-created engine archive. The application archive had
already passed construction/normalization and was copied successfully.

The same native pkg flags with two inert dummy files reproduce the rejection
when the ordinary executable-shaped file contains holes: libarchive emits GNU
sparse 1.0 PAX data on a regular type-0 member. The input-only engine adapter
checks the exact file identity, mode, size, epoch, owner labels, extent bounds,
complete reconstructed SHA-256, unchanged manifest bytes and zero tar trailer;
it emits dense regular input. The final strict validator continues to reject all
sparse/device/link output. The original archives are never modified.

Native pkg also omits empty scripts. Missing is accepted only when no hooks are
declared; required hooks and exact percent-encoded bodies remain mandatory.

The clean b933 engine directly needs libc/libgcc_s/libm/libthr. Native pkg derives
those ELF dependencies rather than copying the supplied shlib list. libsys is a
transitive dependency of target libc; the reuse component explicitly verifies it.
The original runtime/input provenance retains its five-library declaration; the
native projection and transitive closure are recorded separately.

Continuation reuses the exact 6e67d459... application bytes and copies the exact
4311bfe6... engine archive, canonicalizing only its representation and UID/GID.
No application/engine rebuild, bootstrap, dependency reinstall or media deletion.
Runtime source remains 4cd2747ed; original application packaging helper remains
2aa770e9. Corrected normalization helpers are separate continuation provenance.

Dense/sparse native controls pass strict native-reader verification. Overlap,
out-of-bounds extents, device/link members, payload mismatch and nonzero trailer
controls are rejected. Live installation and acceptance remain pending root run.
