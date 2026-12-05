#!/bin/sh
# Private native daemon child: guard once, then replace this process; never evaluate command text.
set -u
php=$1
guard=$2
service_id=$3
mode=$4
shift 4
"$php" "$guard" "$service_id" || exit 75
if [ "$mode" = once ]; then
    exec "$@"
fi
# Successful finite worker rotations are not crashes. Any failed cycle leaves recovery to daemon(8).
worker=
trap 'if [ -n "$worker" ]; then kill -TERM "$worker" 2>/dev/null || :; wait "$worker" 2>/dev/null || :; fi; exit 0' TERM INT
while :; do
    "$@" &
    worker=$!
    wait "$worker"
    result=$?
    worker=
    [ "$result" -eq 0 ] || exit "$result"
    # A nonproductive successful command must not create a CPU-intensive recycle loop.
    sleep 1 &
    worker=$!
    wait "$worker"
    worker=
    "$php" "$guard" "$service_id" cycle || exit 75
done
