<?php
declare(strict_types=1);
// Keep accepted 5A assertions. Its pre-5B concern diagnostics are superseded by
// actual current authenticated 5B/5C/5D callback and concurrency assertions.
$loader = require $argv[1];
$loader->addPsr4('App\\', dirname(__DIR__, 2) . '/backend/src', true);
$loader->setClassMapAuthoritative(false);
$original = dirname(__DIR__) . '/Application/bootstrap.php';
$source = file_get_contents($original);
$marker = '$repo=$di->get(App\Entity\Repository\StationQueueRepository::class);';
if (substr_count($source, $marker) !== 1) {
    throw new RuntimeException('Accepted readiness diagnostic boundary changed.');
}
$prefix = explode($marker, $source, 2)[0];
eval('?>' . $prefix);
foreach ($stations as $station) {
    $station->backend_type = App\Radio\Enums\BackendAdapters::StreamEngine;
    $em->persist($station);
}
$em->flush();
$feedback = $di->get(App\Radio\Backend\Command\FeedbackCommand::class);
check($feedback->runWithEventId($stations['a'], true, ['media_id' => (string)$media['a']->id, 'sq_id' => (string)$queues['a']->id], 'consolidated-readiness-history'), 'current feedback identity establishes analytics precondition');
require dirname(__DIR__) . '/Application/repository_checks.php';
