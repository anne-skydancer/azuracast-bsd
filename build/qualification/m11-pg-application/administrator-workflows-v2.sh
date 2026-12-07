#!/bin/sh
# Reviewed fixture-layout repair and fresh test invocation; no package installation.
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
die() { echo "$*" >&2; exit 1; }
case "${1:-}" in --help|-h) echo 'Administrator-only installed queue/feedback/restart/setup-recovery qualification.'; exit 0;; run) [ "$#" = 1 ] || exit 64;; *) die 'Select run explicitly.';; esac
[ "$(id -u)" = 0 ] || die 'Administrator execution is required.'
[ "$(sysctl -n security.jail.jailed)" = 1 ] && [ "$(hostname)" = azuracast-test.skydancerfamily.net ] || die 'Wrong target.'
inputs=/var/tmp/m11-pg-app-inputs.cd34cAdD/m11-pg-app-batch-v1
home=/var/tmp/m11-pg-app-batch.cgyGIP6C/home
[ -d "$inputs" ] && [ ! -L "$inputs" ] && [ "$(stat -f %u "$inputs")" = 0 ] || die 'Original frozen input directory is unavailable.'
[ -d "$home" ] && [ ! -L "$home" ] || die 'Original private fixture home is unavailable.'
uid=$(id -u m11pgqual)
[ "$uid" != 0 ] && [ "$(stat -f %u "$home")" = "$uid" ] && [ "$(stat -f %Lp "$home")" = 700 ] || die 'Fixture identity/home differs.'
[ ! -e "$home/run.ZcqSZNkz/cluster/postmaster.pid" ] || die 'Prior cluster has a PID file; preserve and inspect it.'
[ "$(sha256 -q /usr/local/sbin/pkg-static)" = eb1847c865ec77d43775f571603375d4c6b484781287143b53b11aed03002aa5 ] || die 'Package manager differs.'
[ "$(sha256 -q "$inputs/run-installed.sh")" = b197a4270f08d85f9ce5a795d8b782d8c422b69642e7985d921d788f7b9613b7 ] || die 'Original runner differs.'
[ "$(sha256 -q "$inputs/compatibility.php")" = ee6b69d720afff7a19e37a97eaa040f115e54f2330c167d87d255b04e5e286ae ] || die 'Original PHP assertions differ.'
[ "$(sha256 -q "$inputs/application/backend/src/AppFactory.php")" = 70426068f956da3afa5ec8d6d1b4bc0646fa7718b7822d32b912d2dec6b8c287 ] || die 'Application factory differs.'
[ "$(sha256 -q "$inputs/application/backend/src/Plugins.php")" = e38cd8424b99a0b86ea7b35a26a094ee362708581ba4375a427f9af35bc5643f ] || die 'Plugin loader differs.'
backup_owned=no
[ ! -e "$home/run.Jr2fQsjj/cluster/postmaster.pid" ] || die 'Original failed checkpoint is not stopped.'
umask 077
work=$(mktemp -d /var/tmp/m11-pg-app-resume.XXXXXXXX)
finish() {
 status=$?
 trap - EXIT HUP INT TERM
 if [ ! -e "$work/result.txt" ]; then printf 'resume_exit_status=%s\nphase=incomplete\n' "$status" >"$work/result.txt"; fi
 ps -axo pid,uid,comm >"$work/processes-final.txt"
 if [ "$backup_owned" = yes ]; then
  set -- -C /var/tmp "${work##*/}" m11-pg-app-batch.cgyGIP6C/home -C /var/azuracast backups
 else
  set -- -C /var/tmp "${work##*/}" m11-pg-app-batch.cgyGIP6C/home
 fi
 if tar -czf "$work.tar.gz" "$@"; then
  chmod 0600 "$work.tar.gz"
  sha256 "$work.tar.gz"
 else status=1; fi
 echo "Evidence: $work"
 echo 'Keep all earlier runs, installed packages and fixture account for review.'
 exit "$status"
}
trap finish EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/empty-repositories" "$work/cache"
cat >"$work/pkg.conf" <<EOF
PKG_CACHEDIR: "$work/cache";
REPO_AUTOUPDATE: false;
HANDLE_RC_SCRIPTS: false;
PKG_ENABLE_PLUGINS: false;
EOF
pkg_local() { /usr/bin/env -i PATH="$PATH" /usr/local/sbin/pkg-static -C "$work/pkg.conf" -R "$work/empty-repositories" "$@"; }
pkg_local query -a '%n|%v|%o' | sort >"$work/installed-before.txt"
[ "$(sha256 -q "$work/installed-before.txt")" = 9160a705fb09780d56620926e35ef8493fce5bcad64b36c1e692e08a20a000ea ] || die 'Installed candidate inventory differs.'
pkg_local check -d -a >"$work/package-checks.txt" 2>&1
pkg_local check -s -a >>"$work/package-checks.txt" 2>&1
plugins=$inputs/application/plugins
if [ -e "$plugins" ] || [ -L "$plugins" ]; then
 [ -d "$plugins" ] && [ ! -L "$plugins" ] && [ "$(stat -f %u "$plugins")" = 0 ] && [ "$(stat -f %Lp "$plugins")" = 755 ] || die 'Unexpected plugin path; preserve and review it.'
 [ -z "$(find "$plugins" -mindepth 1 ! -name .gitkeep -print)" ] || die 'Unexpected plugin contents; preserve and review them.'
else
 install -d -o root -g wheel -m 0755 "$plugins"
fi
if [ -e "$plugins/.gitkeep" ] || [ -L "$plugins/.gitkeep" ]; then
 [ -f "$plugins/.gitkeep" ] && [ ! -L "$plugins/.gitkeep" ] && [ ! -s "$plugins/.gitkeep" ] || die 'Unexpected placeholder.'
else
 install -o root -g wheel -m 0644 /dev/null "$plugins/.gitkeep"
fi
printf 'Restored exact empty plugins/.gitkeep from source2e531489a26d. No application code or assertion changed.\n' >"$work/layout-repair.txt"
sha256 "$plugins/.gitkeep" >>"$work/layout-repair.txt"
# The existing migration command writes its recovery dump to this standard path.
# Prepare only this disposable fixture directory; never chown existing data.
if [ -e /var/azuracast ] || [ -L /var/azuracast ]; then
 [ -d /var/azuracast ] && [ ! -L /var/azuracast ] && [ "$(stat -f %u /var/azuracast)" = 0 ] && [ "$(stat -f %Lp /var/azuracast)" = 755 ] || die 'Unexpected application parent; preserve and review it.'
else
 install -d -o root -g wheel -m 0755 /var/azuracast
fi
if [ -e /var/azuracast/backups ] || [ -L /var/azuracast/backups ]; then
 [ -d /var/azuracast/backups ] && [ ! -L /var/azuracast/backups ] && [ "$(stat -f %u /var/azuracast/backups)" = "$uid" ] && [ "$(stat -f %Lp /var/azuracast/backups)" = 700 ] || die 'Unexpected backup directory; preserve and review it.'
 [ -z "$(find /var/azuracast/backups -mindepth 1 -print)" ] || die 'Existing backup data must be reviewed, never overwritten or restored blindly.'
else
 install -d -o m11pgqual -g m11pgqual -m 0700 /var/azuracast/backups
fi
backup_owned=yes
stat -f '%N|%u|%g|%Lp' /var/azuracast /var/azuracast/backups >"$work/backup-prerequisite.txt"

if [ -e "$inputs/run-workflows-v2.sh" ] || [ -L "$inputs/run-workflows-v2.sh" ]; then
 [ -f "$inputs/run-workflows-v2.sh" ] && [ ! -L "$inputs/run-workflows-v2.sh" ] && [ "$(sha256 -q "$inputs/run-workflows-v2.sh")" = 22d88f00cf266f10ae21fd0515b4d0c085e500f1b344bf7c445208a6e27c3f6e ] || die 'Unexpected existing workflow fixture.'
else
 install -o root -g wheel -m 0644 /dev/null "$inputs/run-workflows-v2.sh"
 cat >"$inputs/run-workflows-v2.sh" <<'WORKFLOW_RUNNER'
#!/bin/sh
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
[ "$(id -u)" != 0 ] && [ "$(id -un)" = m11pgqual ] || exit 1
[ "$(hostname)" = azuracast-test.skydancerfamily.net ] || exit 1
[ "$#" = 2 ] || exit 64
inputs=$1
home=$2
umask 077
run=$(mktemp -d "$home/workflow.XXXXXXXX")
mkdir "$run/socket" "$run/temp" "$run/temp-recovery" "$run/uploads" "$run/data" "$run/recovery-socket"
export HOME="$home" PGHOST="$run/socket" PGPORT=15432 PGUSER=m11_pg_owner
export POSTGRES_HOST="$PGHOST" POSTGRES_PORT="$PGPORT" POSTGRES_USER=app_qualification POSTGRES_PASSWORD=''
export APPLICATION_ENV=development ENABLE_REDIS=false AZURACAST_DATA_DIR="$run/data"
export PGOPTIONS='-c statement_timeout=30000 -c lock_timeout=5000'
export COMPOSER_VENDOR_DIR="$inputs/application/vendor"
active=$run/cluster
started=no
cleanup() {
 result=$?
 trap - EXIT HUP INT TERM
 stop=0
 if [ "$started" = yes ]; then pg_ctl -D "$active" -m fast -w -t 30 stop >>"$run/shutdown.log" 2>&1 || stop=$?; fi
 set +e
 pg_ctl -D "$active" status >>"$run/shutdown.log" 2>&1
 status=$?
 set -e
 if [ "$started" = yes ] && { [ "$stop" != 0 ] || [ "$status" != 3 ] || [ -e "$active/postmaster.pid" ]; }; then result=1; fi
 printf 'workflow_exit_status=%s\nshutdown_exit_status=%s\npost_shutdown_status=%s\n' "$result" "$stop" "$status" >"$run/result.txt"
 echo "Unprivileged workflow evidence: $run"
 exit "$result"
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
initdb -D "$active" -U m11_pg_owner --encoding=UTF8 --locale=C --auth-local=trust --auth-host=reject >"$run/initdb.log" 2>&1
cat >>"$active/postgresql.conf" <<EOF
listen_addresses = ''
unix_socket_directories = '$run/socket'
port = 15432
logging_collector = off
log_destination = 'stderr'
EOF
started=yes
pg_ctl -D "$active" -l "$run/server.log" -w -t 30 start >"$run/startup.log" 2>&1
psql -X -v ON_ERROR_STOP=1 -d postgres -c 'CREATE ROLE app_qualification LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE' >"$run/create-role.log" 2>&1
createdb -O app_qualification m11_workflow >>"$run/create-role.log" 2>&1
createdb -O app_qualification m11_incomplete >>"$run/create-role.log" 2>&1
export POSTGRES_DB=m11_workflow
/usr/bin/timeout 180 php "$inputs/workflows-v2.php" "$inputs/application" "$run" workflow >"$run/application.log" 2>&1
php "$inputs/application/backend/bin/azuractl" probe -s postgresql >"$run/probe-ready.json" 2>&1
if POSTGRES_USER=m11_nonexistent_role php "$inputs/application/backend/bin/azuractl" probe -s postgresql >"$run/probe-wrong-role.json" 2>&1; then echo 'Wrong-role probe unexpectedly succeeded'; exit 1; fi
if POSTGRES_DB=m11_incomplete php "$inputs/application/backend/bin/azuractl" probe -s postgresql >"$run/probe-incomplete-schema.json" 2>&1; then echo 'Incomplete-schema probe unexpectedly succeeded'; exit 1; fi
pg_ctl -D "$active" -m fast -w -t 30 stop >"$run/outage-stop.log" 2>&1
started=no
if php "$inputs/application/backend/bin/azuractl" probe -s postgresql >"$run/probe-offline.json" 2>&1; then echo 'Offline probe unexpectedly succeeded'; exit 1; fi
started=yes
pg_ctl -D "$active" -l "$run/server.log" -w -t 30 start >"$run/outage-restart.log" 2>&1
php "$inputs/application/backend/bin/azuractl" probe -s postgresql >"$run/probe-recovered.json" 2>&1
/usr/bin/timeout 30 php "$inputs/workflows-v2.php" "$inputs/application" "$run" verify >"$run/restart-verification.log" 2>&1
pg_ctl -D "$active" -m fast -w -t 30 stop >"$run/workflow-stop.log" 2>&1
started=no
set +e
pg_ctl -D "$active" status >>"$run/workflow-stop.log" 2>&1
status=$?
set -e
[ "$status" = 3 ] && [ ! -e "$active/postmaster.pid" ] || exit 1
# Recover a COPY of the actual prior failed setup checkpoint; preserve the original.
original=$home/run.Jr2fQsjj/cluster
[ -d "$original" ] && [ ! -L "$original" ] && [ ! -e "$original/postmaster.pid" ] || exit 1
[ -z "$(find "$original" -type l -print)" ] || exit 1
find "$original" -type f -exec sha256 -r {} + >"$run/checkpoint-before.unsorted"
sort "$run/checkpoint-before.unsorted" >"$run/checkpoint-before.sha256"
cp -Rp "$original" "$run/recovered-cluster"
active=$run/recovered-cluster
# Discard only the COPY's stale runtime arguments before starting its new instance.
rm -f "$active/postmaster.opts"
cat >>"$active/postgresql.conf" <<EOF
data_directory = '$active'
unix_socket_directories = '$run/recovery-socket'
port = 15432
EOF
export PGHOST="$run/recovery-socket" POSTGRES_HOST="$run/recovery-socket" POSTGRES_DB=m11_upgrade
started=yes
pg_ctl -D "$active" -l "$run/recovery-server.log" -w -t 30 start >"$run/recovery-startup.log" 2>&1
[ "$(psql -X -At -d postgres -c 'SHOW data_directory')" = "$active" ] || exit 1
/usr/bin/timeout 180 php "$inputs/workflows-v2.php" "$inputs/application" "$run" recover >"$run/setup-recovery.log" 2>&1
find "$original" -type f -exec sha256 -r {} + >"$run/checkpoint-after.unsorted"
sort "$run/checkpoint-after.unsorted" >"$run/checkpoint-after.sha256"
cmp -s "$run/checkpoint-before.sha256" "$run/checkpoint-after.sha256"
echo 'PASS original failed checkpoint files preserved byte-for-byte' >"$run/checkpoint-preservation.txt"
WORKFLOW_RUNNER
fi
[ "$(sha256 -q "$inputs/run-workflows-v2.sh")" = 22d88f00cf266f10ae21fd0515b4d0c085e500f1b344bf7c445208a6e27c3f6e ] || die 'Workflow fixture hash mismatch.'
if [ -e "$inputs/workflows-v2.php" ] || [ -L "$inputs/workflows-v2.php" ]; then
 [ -f "$inputs/workflows-v2.php" ] && [ ! -L "$inputs/workflows-v2.php" ] && [ "$(sha256 -q "$inputs/workflows-v2.php")" = 25d7880f8180187df5b8a07fe92a465e13e8b5a9af43bdd50760bff1a7a7f91d ] || die 'Unexpected existing workflow fixture.'
else
 install -o root -g wheel -m 0644 /dev/null "$inputs/workflows-v2.php"
 cat >"$inputs/workflows-v2.php" <<'WORKFLOW_PHP'
<?php
declare(strict_types=1);
if (trim((string)shell_exec('/usr/bin/id -u'))==='0'
    || trim((string)shell_exec('/bin/hostname'))!=='azuracast-test.skydancerfamily.net') {
    throw new RuntimeException('Use the unprivileged installed qualification fixture.');
}
[$script,$source,$run,$mode]=$argv;
foreach (['LD_PRELOAD','LD_LIBRARY_PATH','ICU_DATA','AZURACAST_TEST_ICU_DATA','AZURACAST_ENV_FILE'] as $name) {
    if (getenv($name)!==false) {throw new RuntimeException('Unexpected relocation/deployment configuration.');}
}
if (!is_dir($run) || !str_starts_with((string)getenv('POSTGRES_HOST'),$run.'/')) {throw new RuntimeException('Private socket/run required.');}
$loader=require $source.'/vendor/autoload.php';$loader->addPsr4('App\\',$source.'/backend/src/',true);
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$environment=App\AppFactory::buildEnvironment([
 App\Environment::APP_ENV=>'development',App\Environment::ENABLE_REDIS=>false,
 App\Environment::TEMP_DIR=>$run.($mode==='recover'?'/temp-recovery':'/temp'),App\Environment::UPLOADS_DIR=>$run.'/uploads',
]);
$builder=App\AppFactory::createContainerBuilder($environment);$di=App\AppFactory::buildContainer($builder);
$app=App\AppFactory::buildAppFromContainer($di);$em=$di->get(App\Doctrine\ReloadableEntityManagerInterface::class);$db=$em->getConnection();
function save(string $name,mixed $value):void {global $run;file_put_contents($run.'/'.$name,json_encode($value,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));}
function check(string $label,bool $ok):void {global $checks,$checkFile; $checks[$label]=$ok;save($checkFile,$checks);echo ($ok?'PASS ':'FAIL ').$label.PHP_EOL;if(!$ok){throw new RuntimeException($label);}}
function snapshot():array {
 global $db;
 return [
  'queue'=>$db->fetchAllAssociative('SELECT id,station_id,media_id,playlist_id,timestamp_cued,timestamp_played,sent_to_autodj,is_played,engine_claim_key,engine_feedback_key FROM station_queue ORDER BY id'),
  'history'=>$db->fetchAllAssociative('SELECT id,station_id,media_id,playlist_id,timestamp_start,timestamp_end,engine_playback_id,engine_playback FROM song_history ORDER BY id'),
  'receipts'=>$db->fetchAllAssociative('SELECT station_id,event_key,payload_hash,acknowledged_at,history_id,protocol_version FROM engine_feedback_receipt ORDER BY station_id,event_key'),
  'stations'=>$db->fetchAllAssociative('SELECT id,engine_instance,engine_reporting,current_song_id FROM station ORDER BY id'),
 ];
}
$checks=[];$checkFile=match($mode){'verify'=>'restart-checks.json','recover'=>'recovery-checks.json',default=>'workflow-checks.json'};
if ($mode==='worker') {
 $job=json_decode(file_get_contents($argv[4]),true,flags:JSON_THROW_ON_ERROR);$id=$argv[5];
 file_put_contents($run.'/ready-'.$id,'ready');$until=hrtime(true)+10_000_000_000;
 while(!is_file($run.'/go-'.$job['batch'])) {if(hrtime(true)>$until){throw new RuntimeException('Barrier timeout.');}usleep(10000);}
 $station=$em->find(App\Entity\Station::class,$job['station']);
 try {
  $result=match($job['action']) {
   'next'=>$di->get(App\Radio\Backend\Command\NextSongCommand::class)->run($station,true,$job['payload']),
   'feedback'=>$di->get(App\Radio\Backend\Command\FeedbackCommand::class)->runWithEventId($station,true,$job['payload'],$job['event']),
  };
  if(isset($job['denied'])) {throw new LogicException('Expected application rejection.');}
  save('worker-'.$id.'.json',['accepted'=>true,'result'=>$result]);
 } catch (RuntimeException $error) {
  if(!isset($job['denied']) || !str_contains($error->getMessage(),$job['denied'])){throw $error;}
  save('worker-'.$id.'.json',['denied'=>true,'reason'=>$error->getMessage()]);
 }
 exit(0);
}
function deniedSnapshot():array { global $db;return snapshot()+['cutoffs'=>$db->fetchAllAssociative('SELECT id,engine_feedback_cutoff_ms FROM station ORDER BY id')]; }
function jobs(array $jobs):array {
 global $run,$source;
 $batch=bin2hex(random_bytes(6));$processes=[];
 foreach($jobs as $i=>$job) {
  $id=$batch.'-'.$i;$job['batch']=$batch;save('job-'.$id.'.json',$job);
  $p=new Symfony\Component\Process\Process([PHP_BINARY,__FILE__,$source,$run,'worker',$run.'/job-'.$id.'.json',$id]);$p->setTimeout(20);$p->start();$processes[$id]=$p;
 }
 try {
  $until=hrtime(true)+10_000_000_000;
  do {
   $ready=true;
   foreach($processes as $id=>$p) {
    if(!$p->isRunning() && !$p->isSuccessful()){throw new RuntimeException('Worker startup: '.$p->getOutput().$p->getErrorOutput());}
    if(!is_file($run.'/ready-'.$id)){$ready=false;}
   }
   if($ready){break;}if(hrtime(true)>$until){throw new RuntimeException('Worker startup barrier timeout.');}usleep(10000);
  } while(true);
  file_put_contents($run.'/go-'.$batch,'go');$results=[];
  foreach($processes as $id=>$p){$p->wait();file_put_contents($run.'/worker-'.$id.'.log',$p->getOutput().$p->getErrorOutput());if(!$p->isSuccessful()){throw new RuntimeException('Worker failed: '.$id);}$results[]=json_decode(file_get_contents($run.'/worker-'.$id.'.json'),true,flags:JSON_THROW_ON_ERROR);}
  return $results;
 } finally {foreach($processes as $p){if($p->isRunning()){$p->stop(1);}}}
}
if ($mode==='verify') {
 $before=json_decode(file_get_contents($run.'/before-restart.json'),true,flags:JSON_THROW_ON_ERROR);
 check('application queue/history/receipts survive PostgreSQL restart',snapshot()===$before);exit(0);
}
if ($mode==='recover') {
 $console=$di->get(App\Console\Application::class);
 $before=$db->fetchAllAssociative('SELECT id,email,auth_password FROM users ORDER BY id');
 check('cloned incomplete checkpoint contains original user',count($before)===1 && $before[0]['email']==='upgrade-qualification@example.invalid');
 check('checkpoint has only accepted baseline',(int)$db->fetchOne('SELECT COUNT(*) FROM app_migrations')===1);
 [$code,$output]=$console->runCommandWithArgs('azuracast:setup',['--bootstrap'=>true]);echo $output.PHP_EOL;
 check('actual setup completes recovered checkpoint',$code===0);
 check('recovery retains original user identifiers and data',$db->fetchAllAssociative('SELECT id,email,auth_password FROM users ORDER BY id')===$before);
 check('recovery applies all eight migrations',(int)$db->fetchOne('SELECT COUNT(*) FROM app_migrations')===8);
 $tool=new Doctrine\ORM\Tools\SchemaTool($em);$diff=array_values(array_filter($tool->getUpdateSchemaSql($em->getMetadataFactory()->getAllMetadata()),static fn($sql)=>$sql!=='DROP TABLE app_migrations'));
 save('recovery-schema-diff.json',$diff);check('recovered schema matches current mappings',$diff===[]);exit(0);
}
if ($mode!=='workflow') {throw new RuntimeException('Unknown test phase.');}
$console=$di->get(App\Console\Application::class);[$code,$output]=$console->runCommandWithArgs('azuracast:setup',['--bootstrap'=>true]);echo $output.PHP_EOL;check('workflow schema setup',$code===0);
$fixtures=[];
foreach(['a','b'] as $name) {
 $station=new App\Entity\Station();$station->name='PG workflow '.$name;$station->short_name='pg_'.$name;$station->radio_base_dir=$run.'/stations/'.$name;
 $station->backend_type=App\Radio\Enums\BackendAdapters::None;$station->frontend_type=App\Radio\Enums\FrontendAdapters::Remote;
 $station->backend_config=['autodj_queue_length'=>6,'duplicate_prevention_time_range'=>0];
 $di->get(App\Radio\Configuration::class)->initializeConfiguration($station);
 $station->backend_type=App\Radio\Enums\BackendAdapters::StreamEngine;$em->persist($station);$em->flush();$em->refresh($station);
 $playlist=$em->getRepository(App\Entity\StationPlaylist::class)->findOneBy(['station'=>$station]);check('persisted default playlist ' . $name,$playlist instanceof App\Entity\StationPlaylist);$playlist->order=App\Entity\Enums\PlaylistOrders::Sequential;$em->persist($playlist);
 foreach(range(1,3) as $n) {
  // Synthetic media metadata; this database test makes no audible-playback claim.
  $filename='Fixture '.$name.' '.$n.'.wav';file_put_contents($station->media_storage_location->path.'/'.$filename,'synthetic database fixture');
  $media=new App\Entity\StationMedia($station->media_storage_location,$filename);$media->title='Track '.$name.' '.$n;$media->artist='PG fixture';$media->length=4;$media->mtime=time();$media->updateMetaFields();$em->persist($media);$em->flush();
  $di->get(App\Entity\Repository\StationPlaylistMediaRepository::class)->addMediaToPlaylist($media,$playlist,$n);$em->flush();
 }
 $sid=$station->id;$pid=$playlist->id;$em->clear();$station=$em->find(App\Entity\Station::class,$sid);$playlist=$em->find(App\Entity\StationPlaylist::class,$pid);
 $di->get(App\Sync\NowPlaying\Task\BuildQueueTask::class)->run($station);
 check('scheduler persisted queue '.$name,(int)$db->fetchOne('SELECT COUNT(*) FROM station_queue WHERE station_id=?',[$station->id])>=4);
 $now=App\Radio\EngineProtocol::nowMs($db);$nonce=bin2hex(random_bytes(16));
 $fixtures[$name]=['station'=>$station->id,'playlist'=>$playlist->id,'storage'=>$station->media_storage_location->id,'instance'=>'v1.'.$now.'.'.$nonce,'nonce'=>$nonce,'issued'=>$now];
}
save('fixtures.json',$fixtures);check('independent station library identifiers',$fixtures['a']['storage']!==$fixtures['b']['storage']);
function nextJob(array $f,int $claim):array {return ['action'=>'next','station'=>$f['station'],'payload'=>['_engine_instance'=>$f['instance'],'_engine_claim_id'=>(string)$claim,'protocol_version'=>2]];}
jobs([nextJob($fixtures['a'],1),nextJob($fixtures['a'],2),nextJob($fixtures['b'],1),nextJob($fixtures['b'],2)]);
foreach($fixtures as $name=>$f){$rows=$db->fetchAllAssociative('SELECT id,engine_claim_key FROM station_queue WHERE station_id=? AND sent_to_autodj=true ORDER BY id',[$f['station']]);check('concurrent distinct claims '.$name,count($rows)===2 && count(array_unique(array_column($rows,'engine_claim_key')))===2);}
$before=snapshot();jobs([nextJob($fixtures['a'],1)]);check('repeated claim reuses persisted row',snapshot()===$before);
jobs([nextJob($fixtures['a'],3),nextJob($fixtures['a'],3)]);
check('concurrent identical claim consumes one row',(int)$db->fetchOne('SELECT COUNT(*) FROM station_queue WHERE station_id=? AND sent_to_autodj=true',[$fixtures['a']['station']])===3);
$em->clear();$station=$em->find(App\Entity\Station::class,$fixtures['a']['station']);$repo=$di->get(App\Entity\Repository\StationQueueRepository::class);$denied=false;
try{$repo->getNextToSendToAutoDj($station,true);}catch(LogicException){$denied=true;}check('claim requires transaction',$denied);
$db->beginTransaction();$row=$repo->getNextToSendToAutoDj($station,true);$rolled=$row->id;$row->sent_to_autodj=true;$em->persist($row);$em->flush();$db->rollBack();$em->clear();
check('rolled-back claim remains available',$db->fetchOne('SELECT sent_to_autodj FROM station_queue WHERE id=?',[$rolled])===false);
jobs([nextJob($fixtures['a'],4)]);check('valid retry claims the rolled-back row',(int)$db->fetchOne('SELECT id FROM station_queue WHERE engine_claim_key=?',[$fixtures['a']['instance'].'.4'])===$rolled);
function position(string $instance,string $kind,int $time,int $occ=1):array {return ['version'=>2,'source'=>'autodj','kind'=>$kind,'sample_rate'=>44100,'occurrence_id'=>$instance.':'.$occ,'output_frame'=>$kind==='started'?0:176400,'position_frames'=>$kind==='started'?0:176400,'cue_in_frames'=>0,'observed_at_ms'=>$time,'duration_frames'=>176400];}
function payload(array $f,array $row,array $p):array {return ['station_id'=>$f['station'],'sq_id'=>(int)$row['id'],'media_id'=>(int)$row['media_id'],'playlist_id'=>(int)$row['playlist_id'],'title'=>'Synthetic reported track','artist'=>'PG fixture','playback'=>$p];}
function event(array $f,int $seq,?int $issued=null):string{return 'v1.'.($issued??$f['issued']).'.'.$f['nonce'].'.'.$seq;}
function feedbackJob(array $f,string $event,array $payload):array {$payload['_engine_instance']=$f['instance'];return ['action'=>'feedback','station'=>$f['station'],'event'=>$event,'payload'=>$payload];}
$f=$fixtures['a'];$first=$db->fetchAssociative('SELECT id,media_id,playlist_id FROM station_queue WHERE engine_claim_key=?',[$f['instance'].'.1']);
$start=payload($f,$first,position($f['instance'],'started',$f['issued']));$job=feedbackJob($f,event($f,1),$start);jobs([$job,$job]);
check('concurrent feedback is acknowledged once',(int)$db->fetchOne('SELECT COUNT(*) FROM song_history WHERE station_id=?',[$f['station']])===1 && (int)$db->fetchOne('SELECT COUNT(*) FROM engine_feedback_receipt WHERE station_id=?',[$f['station']])===1);
$before=snapshot();jobs([$job]);check('feedback replay across PHP processes is idempotent',snapshot()===$before);
$conflict=$job;$conflict['payload']['title']='Conflicting payload';$conflict['denied']='Feedback identity reused';$before=deniedSnapshot();jobs([$conflict]);check('conflicting event identity makes no mutation',deniedSnapshot()===$before);
$foreign=$db->fetchAssociative('SELECT id,media_id,playlist_id FROM station_queue WHERE engine_claim_key=?',[$fixtures['b']['instance'].'.1']);
$bad=feedbackJob($f,event($f,99),payload($f,$foreign,position($f['instance'],'started',$f['issued'],99)));$bad['denied']='belongs to another station';$before=deniedSnapshot();jobs([$bad]);check('foreign station identifiers make no mutation',deniedSnapshot()===$before);
$completed=payload($f,$first,position($f['instance'],'completed',$f['issued']+100));jobs([feedbackJob($f,event($f,2),$completed)]);
$history=$db->fetchAssociative('SELECT duration,engine_playback FROM song_history WHERE station_id=?',[$f['station']]);check('completion persists authoritative reported frames',(float)$history['duration']===4.0 && json_decode($history['engine_playback'],true)['kind']==='completed');
$second=$db->fetchAssociative('SELECT id,media_id,playlist_id FROM station_queue WHERE engine_claim_key=?',[$f['instance'].'.2']);
$past=App\Radio\EngineProtocol::nowMs($db)-App\Radio\EngineProtocol::RETRY_LIFETIME_MS-10000;$old=$f;$old['issued']=$past;$old['nonce']=bin2hex(random_bytes(16));$old['instance']='v1.'.$past.'.'.$old['nonce'];
$oldStart=position($old['instance'],'started',$past);$oldCompleted=payload($old,$second,position($old['instance'],'completed',$past+100));
$expired=feedbackJob($old,event($old,2),$oldCompleted);$expired['denied']='Native delivery expired';$before=deniedSnapshot();jobs([$expired]);check('expired direct feedback makes no mutation',deniedSnapshot()===$before);
$report=['station_id'=>$f['station'],'reporting'=>['version'=>2,'executions'=>[],'original'=>['instance'=>$old['instance'],'event_id'=>event($old,2),'payload'=>$oldCompleted],'start'=>['event_id'=>event($old,1),'playback'=>$oldStart],'terminated'=>true]];
$reconcile=feedbackJob($f,event($f,10),$report);jobs([$reconcile]);
$recovered=$db->fetchAssociative('SELECT id,engine_playback FROM song_history WHERE station_id=? AND engine_playback_id=?',[$f['station'],$old['instance'].':1']);
check('expired observations reconcile into distinct history',$recovered!==false && json_decode($recovered['engine_playback'],true)['reconciled']===true && (int)$db->fetchOne('SELECT COUNT(*) FROM song_history WHERE station_id=?',[$f['station']])===2);
$before=snapshot();jobs([$reconcile]);check('reconciliation replay makes no duplicate mutation',snapshot()===$before);
check('independent station history remains untouched',(int)$db->fetchOne('SELECT COUNT(*) FROM song_history WHERE station_id=?',[$fixtures['b']['station']])===0);
$before=snapshot();[$code,$output]=$console->runCommandWithArgs('azuracast:setup',['--bootstrap'=>true]);echo $output.PHP_EOL;check('subsequent setup preserves queue/history/receipts',$code===0 && snapshot()===$before);
save('before-restart.json',snapshot());
echo 'COMPLETE workflow command-boundary checks; synthetic reported playback is not listener evidence.'.PHP_EOL;
WORKFLOW_PHP
fi
[ "$(sha256 -q "$inputs/workflows-v2.php")" = 25d7880f8180187df5b8a07fe92a465e13e8b5a9af43bdd50760bff1a7a7f91d ] || die 'Workflow fixture hash mismatch.'
ps -axo pid,uid,comm >"$work/processes-before.txt"
set +e
/usr/bin/env -i PATH="$PATH" M11_INPUTS="$inputs" M11_HOME="$home" \
 /usr/bin/su -m m11pgqual -c 'exec /bin/sh -s' <<'RUN' >"$work/application-driver.log" 2>&1
exec /usr/bin/env -i PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin \
 HOME="$M11_HOME" /bin/sh "$M11_INPUTS/run-workflows-v2.sh" "$M11_INPUTS" "$M11_HOME"
RUN
result=$?
set -e
pkg_local query -a '%n|%v|%o' | sort >"$work/installed-after.txt"
cmp -s "$work/installed-before.txt" "$work/installed-after.txt" || die 'Installed inventory unexpectedly changed.'
printf 'workflow_application_phase_exit_status=%s\ncomplete_native_bootstrap=NOT_QUALIFIED\nworkflow_assertions=SEE_UNPRIVILEGED_RESULTS\n' "$result" >"$work/result.txt"
exit "$result"
