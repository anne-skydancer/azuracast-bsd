#!/bin/sh
# Called by application-identity newsyslog, never as a privileged PID-file signal broker.
exec /usr/local/bin/azuractl logs-reopen --json
