> **Milestone 5A update:** PostgreSQL is the sole supported production database.
> Follow [the native PostgreSQL contract](../POSTGRESQL.md). The older MariaDB/distributed recipes below are historical and are not an active installation path.

# Default self-contained jail installation

The guided installer defaults to the integrated layout:

```sh
cp freebsd/env.conf.example freebsd/env.conf
# Edit the INTEGRATED_JAIL_* and shared host-network settings for this host.
sh freebsd/install.sh
```

Run the installer as root on the FreeBSD host. It still asks before creating/starting the jail
and installing services. Unused distributed-jail placeholder addresses need not be configured.
The script does not configure DNS, the host bridge/firewall or production certificates for you.

The PHP/Vue application, current MariaDB service, Valkey, Rust engine and Icecast are co-located.
The application uses loopback for the database; no external database/storage server, NAS or
cloud configuration is needed. The distributed layout remains available with
`sh freebsd/install.sh --mode distributed`; its database configuration uses `--distributed`.

## Required local paths

| Purpose | Path inside the jail |
| --- | --- |
| Application | `/var/azuracast/www` |
| Persistent application state | `/var/azuracast/storage` and existing component state paths |
| Current MariaDB data | `/var/db/mysql` |
| Reserved future PostgreSQL data path | `/var/db/postgres` |
| Station media | `/var/azuracast/stations/<shortcode>/media` |
| Station recordings | `/var/azuracast/stations/<shortcode>/recordings` |
| Station podcasts | `/var/azuracast/stations/<shortcode>/podcasts` |
| Application temporary files | `/var/azuracast/www_tmp` |
| Station temporary files | `/var/azuracast/stations/<shortcode>/temp` |
| Default local backups | `/var/azuracast/backups` |

`05-local-storage.sh` prepares the local roots after the application/database accounts exist.
It preserves file contents and performs no recursive ownership changes, data relocation, mounts
or ZFS administration. Application directories are mode 0750, common temporary directories 0770,
and newly prepared database directories 0700. Existing PostgreSQL directories are left intact;
a new reservation is root-owned until PostgreSQL provisioning assigns its service account.

The PostgreSQL path is a reservation, **not an implemented PostgreSQL migration or running
service**. MariaDB remains the current application database. Schema portability, copied-data
migration, backup and restoration are separate workstreams. Recording directories likewise do
not establish that live recording delivery has been implemented.

Station creation already calls `Station::ensureDirectoriesExist()` through radio configuration.
It creates independent local media/recording/podcast locations automatically. Administrators may
select an existing media location to share its underlying library. Explicit sharing is retained;
the installer does not create per-station database copies or introduce OS account isolation.

ZFS datasets may back these paths, either host-managed or explicitly delegated by the host.
They are optional and do not require ZFS APIs in PHP or Rust. Existing remote storage adapters
remain optional capabilities. The default local paths must work without them.

## Native qualification limits

The build jail qualifies actual PHP/Doctrine/MariaDB storage operations and staged local directory
creation under an unprivileged user. The host installer and jail reboot/service ordering still
require a disposable host-level installation: the build login has no root/jail-administration
privileges. The integrated installer adds `mysql` to the installed application rc dependency
so the local database precedes application startup. No production installation or database is
modified by the test procedure. See the [milestone review](../../audit/2026-12-03/native-storage-integration/REVIEW.md).
