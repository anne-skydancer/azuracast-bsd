<?php
declare(strict_types=1);
require __DIR__.'/common.php';
$id=(int)$argv[3];$action=$argv[4];$s=$em->find(App\Entity\Station::class,$id);
if ($action==='start') {$di->get(App\Radio\Backend\StreamEngine::class)->start($s);}
elseif ($action==='stop') {$di->get(App\Radio\Backend\StreamEngine::class)->stop($s);}
elseif ($action==='sync') {
 $di->get(App\Sync\NowPlaying\Task\BuildQueueTask::class)->run($s);
 file_put_contents($run.'/selection-queue.jsonl',json_encode(['observed_at'=>microtime(true),'queue'=>$db->fetchAllAssociative('SELECT id,station_id,media_id,playlist_id,request_id,sent_to_autodj,is_played,timestamp_cued,timestamp_played FROM station_queue WHERE station_id=? ORDER BY id',[$id])]).PHP_EOL,FILE_APPEND);
 $di->get(App\Sync\NowPlaying\Task\NowPlayingTask::class)->run($s);
}
echo json_encode(['queue'=>$db->fetchAllAssociative('SELECT id,station_id,media_id,playlist_id,request_id,sent_to_autodj,is_played,timestamp_cued,timestamp_played FROM station_queue ORDER BY id'),'history'=>$db->fetchAllAssociative('SELECT id,station_id,media_id,playlist_id,request_id,timestamp_start,timestamp_end FROM song_history ORDER BY id')]);
