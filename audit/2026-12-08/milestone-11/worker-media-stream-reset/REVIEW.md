# Repeated worker failure: scheduled stream reset

Bounded application-owned logs show `Could not delete message ... from the redis
stream` followed by queue process exit 1 repeatedly at the five-minute inventory
schedule. The earlier rotated log also has NOGROUP during a stream-reset window.
Optional MusicBrainz HTTP503 messages are separately caught artwork errors.

CheckMediaTask::run unconditionally called clearQueue(Media), whose real Symfony
Connection cleanup/setup unlinks the stream and recreates its group. An active
worker's prior in-flight ID is then absent; rejecting it produces the exact
TransportException seen in the live logs. The production Messenger transport
with an isolated, unprivileged Valkey reproduces this interleaving. Six rounds
preserving the stream retain in-flight rejection and newly queued work/ACKs.
No live Redis/DB/environment/credentials or service mutations were used.

The repair removes only automatic destructive queue clearing from periodic
inventory. Explicit administrator queue clear commands and transport-error
handling remain unchanged. The constructor signature/injection is retained for
compatibility. Existing media processing re-fetches by storage/path and only
creates absent records, so retained queued work is not a request to replace the
library. Media deletion/path-safety logic is unchanged.

Normal 300-second successful worker exits already use native cycle accounting;
they do not exhaust crash attempts. Final deployed qualification should observe
one normal scan/cycle boundary without a new crash attempt. The updated
application archive must include this source fix; frontend/vendor/dependency
inputs and the verified existing engine package remain unchanged.
