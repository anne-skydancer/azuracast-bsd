# Station artwork buffering on FreeBSD

Radio Entanglements is the second station. The internal proxy recorded three HTTP 500 responses of 572 bytes for station background uploads on 13–14 December 2026. Station asset reads and the profile update still succeeded.

On 28 December a read-only request to the current station background endpoint with 64 bytes reached the application (JSON 403 without credentials). With 131,072 bytes it returned the same 572-byte HTML 500. The application's nginx error log recorded open() errno 13 under www_tmp/nginx_client for that request. No image was submitted to the live endpoint. The original PHP logs had rotated.

The jail's azuracast account is 1001:1001. The client, proxy, uwsgi and scgi temporary directories were 80:1001 (www) with mode 0700 and the same status-change time, 13 December 21:43:47. The upload destination was still 1001:1001. FastCGI and cache already had the right owner. The unprivileged worker could not spool larger request bodies.

The native renderer previously stripped the template's user directive. This FreeBSD nginx is compiled with --user=www --group=www. A root configuration test can select that default and change the owners of registered paths. The original command was not recorded. See nginx [default user selection](https://github.com/nginx/nginx/blob/release-1.30.0/src/core/nginx.c#L1112-L1135), [configuration cycle](https://github.com/nginx/nginx/blob/release-1.30.0/src/core/ngx_cycle.c#L296-L330) and [directory ownership](https://github.com/nginx/nginx/blob/release-1.30.0/src/core/ngx_file.c#L569-L610).

The renderer now writes the effective service user and group. Keep running validation and startup as the application account. An unprivileged nginx master logs that it ignores the user directive. This is expected. The directive specifies the owner when nginx parses the file as root.

## Scope of the live correction

repair.py is specific to the four observed directory inodes in the azuracast-bsd jail on Gatekeeper. It checks all four before changing any owner. It never recurses. The permissions stay 0700. The independent, unprivileged configuration step checks the original hash, tests the candidate next to the active configuration and saves nginx.conf.before-upload-owner before an atomic replacement. A validation failure leaves the existing configuration and any successful directory repairs in place. No service restart is needed. A future configuration regeneration needs the corrected renderer in the deployed package to retain the directive.

## Focused regression

Run as the unprivileged build account from the FreeBSD checkout. Use a short private path to fit the FreeBSD socket limit.

```sh
set -eu
profile="$HOME/.cache/azuracast-qualification/application"
testdir=$(mktemp -d /tmp/acu.XXXXXXXX)
export PHPRC="$profile/php.ini"
"$profile/bin/php" tests/NativeDistribution/station_proxy.php "$profile/milestone5e/vendor/autoload.php" "$testdir/proxy" "$profile"
TMPDIR="$testdir" "$profile/bin/php" tests/NativeDistribution/station_artwork.php "$profile/milestone5e/vendor/autoload.php" "$testdir/art"
```

Both passed on FreeBSD with PHP 8.5.13 and the same nginx 1.30.8 executable as the installation (SHA-256 6e23d91ae4e431f4bf2a9269beecbe083867b086be54ce803258fa32be127705). The first validates the generated service identity, real station includes and native parsing. The second exercises the station POST and GET controllers, file handling, image encoding, replacement and isolation with synthetic PNGs. It supplies the station context directly and does not test a browser login.
