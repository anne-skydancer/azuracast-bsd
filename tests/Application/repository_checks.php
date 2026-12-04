<?php
// This include runs against the migrated, disposable PostgreSQL application database.
$s=$stations['a']; $s->enable_streamers=true; $em->persist($s); $em->flush();
$playlist=new App\Entity\StationPlaylist($s); $playlist->name='Native qualification'; $em->persist($playlist); $em->flush();
$pm=$di->get(App\Entity\Repository\StationPlaylistMediaRepository::class);
$pm->addMediaToPlaylist($media['a'],$playlist); $em->flush();
foreach (App\Entity\Enums\PlaylistOrders::cases() as $order) {
    $playlist->order=$order; $em->persist($playlist); $em->flush();
    $pm->resetQueue($playlist);
    check(count($pm->getQueue($playlist))===1,'playlist repository '.$order->value);
}
$schedules=$di->get(App\Entity\Repository\StationScheduleRepository::class);
$schedules->setScheduleItems($playlist,[['start_time'=>1200,'end_time'=>1300,'start_date'=>null,'end_date'=>null,'days'=>[1,2,3,4,5,6,7]]]);
check(count($schedules->getAllScheduledItemsForStation($s))===1,'schedule boolean join query');
$listenerRepo=$di->get(App\Entity\Repository\ListenerRepository::class);
$client=new NowPlaying\Result\Client('123','127.0.0.1','Native qualification');
$listenerRepo->update($s,[$client]);$listenerRepo->update($s,[$client]);
check((int)$connection->fetchOne('SELECT COUNT(*) FROM listener')===1,'listener ingestion update does not duplicate active client');
$listenerRepo->update($s,[]);
check((int)$connection->fetchOne('SELECT COUNT(*) FROM listener WHERE timestamp_end IS NOT NULL')===1,'listener end update');
$listener=$em->find(App\Entity\Listener::class, (int)$connection->fetchOne('SELECT id FROM listener LIMIT 1'));
$listener->timestamp_start=new DateTimeImmutable('2026-12-04 01:02:03.123456 +05:30');
$em->persist($listener); $em->flush(); $em->refresh($listener);
check($listener->timestamp_start->format('Y-m-d H:i:s.u P')==='2026-12-03 19:32:03.123456 +00:00', 'ORM UTC microsecond round trip');
$connection->beginTransaction(); $rejected=false;
try { $connection->executeStatement('UPDATE station_queue SET station_id = -1 WHERE id = ?', [$queues['a']->id]); }
catch (Doctrine\DBAL\Exception\ForeignKeyConstraintViolationException) { $rejected=true; }
finally { $connection->rollBack(); }
check($rejected, 'PostgreSQL station foreign key enforced');
// Backdate history so the actual hourly/daily aggregation task runs.
$connection->executeStatement("UPDATE song_history SET timestamp_start = CURRENT_TIMESTAMP - INTERVAL '2 days', timestamp_end = CURRENT_TIMESTAMP - INTERVAL '2 days' + INTERVAL '8 seconds'");
$di->get(App\Sync\Task\RunAnalyticsTask::class)->run(true);
check((int)$connection->fetchOne('SELECT COUNT(*) FROM analytics WHERE station_id IS NULL')>0,'actual analytics task PostgreSQL ingestion');
file_put_contents($run.'/web-fixture.json', json_encode(['station_id'=>$s->id,'key'=>$s->adapter_api_key]));

$engine = $di->get(App\Radio\Backend\StreamEngine::class);
$config = $engine->getCurrentConfiguration($s);
$engine->verifyConfig($config);
check(str_contains($config, 'station_id = '.$s->id) && str_contains($config, $s->adapter_api_key), 'PHP-generated engine configuration passes accepted native binary verifier');
