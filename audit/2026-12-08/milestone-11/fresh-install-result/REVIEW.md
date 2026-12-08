# Fresh installation — PASS, 8 December 2026

The single authenticated job `/root/azuracast-fresh-install.JziepRGY` successfully installed and initialized `azuracast-bsd`, hostname `radio.skydancerfamily.net`, FreeBSD 15.1-RELEASE-p8/amd64.

| Phase | Exit | Seconds |
|---|---:|---:|
| Exact offline packages and installed metadata/checksums | 0 | 16.923 |
| Exact 14,460-file application payload, ownership and modes | 0 | 1.242 |
| Existing native bootstrap and local dependencies/schema/services | 0 | 2.391 |
| Existing minute scheduler enablement | 0 | 0.014 |
| Native readiness/owners, first-run registration and web asset | 0 | 0.406 |

The run used 112 archived inputs: 110 native runtime packages, the completed application package and the pinned pkg bootstrap archive. Nothing was rebuilt. Runtime source is `31616223bdb5602f47707e071496674cac176d2e`; packaging is `23cb9b08d25b979279d1b47776ad3a8818676c89`; installation qualifier is `2ada34792cc1bdae138055cfe3625d1c291c06af`.

Application archive SHA256: `1a12e7f1e51f4041e52b10ed642a708793de0c70dbaeae53537b97776945aa90`.
Host program SHA256: `a7e478c508df4eddcbc462b6790a63545d9d248ff23684bb286dfe46f0301cd7`.
Input bundle SHA256: `5444e5871d0fd77619860c1efaf8d182682f2331a9ac91998f55a0a9077ffc9f`.
Final exported receipt SHA256: `27ea0b1feb0e50696e7308d1c0d05e44eb58aa87df5d9e46e9a3c433640521c0`.

Six exported receipts are retained alongside this report. Original private logs remain at the named root job directory; installed staging is `/var/db/azuracast-fresh-inputs.WaaatBoC`. The report records the exact frozen programs' successful exits; it does not claim independent access to private logs.

## First use

Open **https://10.8.0.200:9443/setup** from the trusted administration network. The initial certificate is self-signed for the radio hostname. Create the administrator and station, finish the site URL/settings, upload chosen tracks through Media Manager or application-managed SFTP on port 2022, enable the playlist and start broadcasting. Use the actual dashboard listen links.

No default administrator/password, synthetic station or sample-media library was created. Actual audible playback in this new jail remains pending station/media setup; earlier decoded-listener evidence is preserved within its original scope.

The services retain wildcard listeners and may answer on both assigned IPs. The application address is .200 and the intended Icecast endpoint is .201 in the same jail. Exclusive per-IP isolation and automatic .201 advertised URL configuration are not claimed. Keep the local Icecast frontend host unset; that field selects external management.

Existing `/storage/music`, NAS, infrastructure, DNS, networking and proxies were outside this installation. The existing qualification jail remains separate. This run did not include a jail restart or upgrade/rollback qualification. All accepted milestone evidence and documented resource, storage, security and release qualification limits remain applicable.

Next: Anne completes normal first-run setup in the browser. No further terminal action is needed. The installation job must not be replayed against this initialized system.
