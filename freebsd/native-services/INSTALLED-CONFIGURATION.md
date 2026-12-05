# Native installed configuration boundary — M11 implementation contract

This contract is implemented and covered by focused native source tests. It is not a claim of package installation, root privilege-drop, actual boot or full M11 qualification.

The installed profile supplies two **trusted bootstrap** values before invoking PHP as the unprivileged application service identity:

```text
AZURACAST_ENV_FILE=/var/db/azuracast/config/application.env
AZURACAST_DATA_DIR=/var/db/azuracast
```

These are conventional layout examples; the administrator may choose other absolute paths. Package-owned code remains separately beneath the selected installation prefix. No station media filesystem, pool, mount protocol or infrastructure provider is required by these settings.

`AZURACAST_ENV_FILE` selects the application-owned dotenv data file. `AZURACAST_DATA_DIR` relocates the existing parent-data layout: default station directory, uploads, temporary data, local lifecycle state and native component configuration. Explicit existing station storage definitions remain independent. Data and lifecycle state must remain on available local storage; declared remote media is not the ownership registry.

The application file cannot retarget either bootstrap path. When a bootstrap data root is supplied, lifecycle state is pinned to its `service-state` directory, or to an explicit `SERVICE_STATE_DIR` supplied by that same bootstrap. This preserves the ability to find/stop owned processes if the application file later becomes missing, unreadable or malformed. Existing source/qualification profiles without the new data-root setting keep their prior path defaults and explicit state setting.

One loader supplies both direct Environment construction and AppFactory. Explicit zero and empty values are retained: `NATIVE_SFTPGO_ENABLED=0` disables the listener, and an intentionally empty PostgreSQL password is not silently replaced by an inherited value. Mandatory SFTP capability still has to be packaged and qualified; listener enablement remains administrator-controlled.

The pinned dotenv parser can silently discard an unfinished final multiline value. A unique appended parse marker verifies complete input consumption using that parser's existing grammar; no vendor source, lockfile or alternative parser is introduced. The marker is removed before settings are exposed. Valid multiline values remain supported. An application file cannot redirect the loader to another file through its own contents.

The loader reports `loaded`, `missing`, `invalid` or `not_used`; `loaded` means syntactically consumed, **not operationally configured**. With an explicitly selected file, missing/unreadable/malformed configuration blocks container/application startup and native dependency probes before fallback credentials can be used. Bare azuractl stop/status remain available without constructing the application or connecting to the database/cache. Only fixed non-sensitive configuration diagnostics are exposed by the administrative utility.

Legacy source-profile defaults are retained for baseline reproduction. Packaged service entry points must select the external file explicitly; they must not rely on a writable code-root azuracast.env. Installed configuration completeness, database/schema/activation state, credential recovery, root-owned bootstrap configuration and actual boot still require the subsequent M11 installed qualification.
