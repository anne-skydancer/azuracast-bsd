<?php

declare(strict_types=1);

namespace App\Entity;

use Doctrine\ORM\Mapping as ORM;

#[ORM\Entity, ORM\Table(name: 'engine_feedback_receipt'), ORM\Index(name: 'idx_feedback_history', columns: ['history_id'])]
final class EngineFeedbackReceipt
{
    #[ORM\Id, ORM\ManyToOne, ORM\JoinColumn(name: 'station_id', nullable: false, onDelete: 'CASCADE')]
    public Station $station;

    #[ORM\Id, ORM\Column(length: 200)]
    public string $event_key;

    #[ORM\Column(length: 64)]
    public string $payload_hash;

    #[ORM\ManyToOne, ORM\JoinColumn(name: 'history_id', nullable: true, onDelete: 'SET NULL')]
    public ?SongHistory $history;

    #[ORM\Column(type: 'datetime_immutable')]
    public \DateTimeImmutable $acknowledged_at;

    public function __construct(Station $station, string $eventKey, string $hash, SongHistory $history)
    {
        $this->station = $station;
        $this->event_key = $eventKey;
        $this->payload_hash = $hash;
        $this->history = $history;
        $this->acknowledged_at = new \DateTimeImmutable('now', new \DateTimeZone('UTC'));
    }
}
