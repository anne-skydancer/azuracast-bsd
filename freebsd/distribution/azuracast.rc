#!/bin/sh
# PROVIDE: azuracast
# REQUIRE: DAEMON NETWORKING postgresql valkey
# KEYWORD: shutdown
# Administrator installs/enables this definition; qualification never installs it.
. /etc/rc.subr
name=azuracast
desc="AzuraCast native application services"
rcvar=azuracast_enable
load_rc_config "$name"
: ${azuracast_enable:="NO"}
: ${azuracast_path:="/usr/local/share/azuracast"}
: ${azuracast_php:="/usr/local/bin/php"}
# Deliberately separate from rc.subr's reserved ${name}_user variable.
: ${azuracast_service_account:="azuracast"}
: ${azuracast_env_file:="/var/db/azuracast/config/application.env"}
: ${azuracast_data_dir:="/var/db/azuracast"}
required_files="${azuracast_path}/backend/bin/azuractl"
start_cmd="azuracast_control start"
stop_cmd="azuracast_control stop"
restart_cmd="azuracast_control restart"
status_cmd="azuracast_control status"
# No blanket reload: only azuractl reload -s nginx has qualified safe semantics.
azuracast_control()
{
    case "$1" in start|stop|restart|status) ;; *) return 1 ;; esac
    account_uid=$(/usr/bin/id -u "${azuracast_service_account}") || return 1
    [ "${account_uid}" -ne 0 ] || { warn "The application service account must be unprivileged"; return 1; }
    if [ "$(/usr/bin/id -u)" -eq 0 ]; then
        # All application configuration is read AFTER dropping identity. Values are data,
        # never interpolated into shell code; the outer login shell only execs fixed sh.
        /usr/bin/env AZURACAST_ENV_FILE="${azuracast_env_file}" AZURACAST_DATA_DIR="${azuracast_data_dir}" AZURACTL_PHP="${azuracast_php}" \
            AZURACTL_PATH="${azuracast_path}/backend/bin/azuractl" AZURACTL_ACTION="$1" \
            PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
            /usr/bin/su -m "${azuracast_service_account}" -c 'exec /bin/sh -s' <<'AZURACTL_RUN'
exec "$AZURACTL_PHP" "$AZURACTL_PATH" "$AZURACTL_ACTION"
AZURACTL_RUN
    elif [ "$(/usr/bin/id -u)" -eq "${account_uid}" ]; then
        /usr/bin/env AZURACAST_ENV_FILE="${azuracast_env_file}" AZURACAST_DATA_DIR="${azuracast_data_dir}" "${azuracast_php}" "${azuracast_path}/backend/bin/azuractl" "$1"
    else
        warn "Run as the configured application account or an authorized OS administrator"
        return 1
    fi
}
run_rc_command "$1"
