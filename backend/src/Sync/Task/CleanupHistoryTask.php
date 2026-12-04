<?php

declare(strict_types=1);

namespace App\Sync\Task;

use App\Container\EntityManagerAwareTrait;
use App\Container\SettingsAwareTrait;
use App\Entity\Repository\ListenerRepository;
use App\Entity\Repository\SongHistoryRepository;
use App\Entity\Repository\StationQueueRepository;
use App\Entity\Station;
use App\Entity\StationQueue;
use App\Radio\EngineProtocol;

final class CleanupHistoryTask extends AbstractTask
{
    use SettingsAwareTrait;
    use EntityManagerAwareTrait;

    public function __construct(
        private readonly SongHistoryRepository $historyRepo,
        private readonly StationQueueRepository $queueRepo,
        private readonly ListenerRepository $listenerRepo,
    ) {
    }

    public static function getSchedulePattern(): string
    {
        return '17 * * * *';
    }

    public function run(bool $force = false): void
    {
        // Offline stations also advance their persistent rejection watermark before pruning.
        $em = $this->em;
        foreach ($em->getRepository(Station::class)->findBy([], ['id' => 'ASC']) as $station) {
            $em->wrapInTransaction(function () use ($em, $station): void {
                $em->getConnection()->fetchOne('SELECT id FROM station WHERE id = ? FOR UPDATE', [$station->id]);
                $em->refresh($station);
                EngineProtocol::advanceWindow($station, $em->getConnection());
                $em->persist($station);
            });
        }

        // Clear station queue independent of history settings.
        $this->queueRepo->cleanup(StationQueue::DAYS_TO_KEEP);

        // Clean up history and listeners according to user settings.
        $daysToKeep = $this->readSettings()->history_keep_days;
        if (0 !== $daysToKeep) {
            $this->historyRepo->cleanup($daysToKeep);
            $this->listenerRepo->cleanup($daysToKeep);
        }
    }
}
