<?php

declare(strict_types=1);

namespace App\Entity\Api\NowPlaying;

use App\Entity\Api\ResolvableUrl;
use DeepCopy\DeepCopy;
use DeepCopy\Filter\ReplaceFilter;
use DeepCopy\Matcher\PropertyTypeMatcher;
use OpenApi\Attributes as OA;
use Psr\Http\Message\UriInterface;

#[OA\Schema(
    schema: 'Api_NowPlaying',
    required: ['*'],
    type: 'object'
)]
class NowPlaying
{
    #[OA\Property]
    public Station $station;

    #[OA\Property]
    public Listeners $listeners;

    #[OA\Property]
    public Live $live;

    #[OA\Property]
    public ?CurrentSong $now_playing = null;

    #[OA\Property]
    public ?StationQueue $playing_next = null;

    /** @var SongHistory[] */
    #[OA\Property]
    public array $song_history = [];

    #[OA\Property(
        description: 'Whether the stream is currently online.',
        example: true
    )]
    public bool $is_online = false;

    #[OA\Property(
        description: 'Debugging information about where the now playing data comes from.',
        enum: ['hit', 'database', 'station']
    )]
    public ?string $cache = null;

    /** @var array<string, mixed>|null Versioned emitted-frame timeline, distinct from listener delivery. */
    #[OA\Property(type: 'object', additionalProperties: true)]
    public ?array $playback = null;

    /** @var array<string, mixed>|null Last confirmed evidence, explicitly not current playback. */
    #[OA\Property(type: 'object', additionalProperties: true)]
    public ?array $last_confirmed_playback = null;

    public function applyPlayback(?array $snapshot): void
    {
        $this->playback = $snapshot;
        // Public structural timing does not publish suppressed or unconfirmed source metadata.
        if ($this->playback !== null) {
            foreach (['active', 'completed'] as $group) {
                foreach ($this->playback[$group] as &$position) {
                    unset($position['metadata']);
                }
                unset($position);
            }
        }
        if (!$this->now_playing?->native_timeline) {
            return;
        }
        $this->now_playing->playback = null;
        if ($snapshot === null) {
            return;
        }
        foreach ($snapshot['active'] as $position) {
            if ($position['occurrence_id'] === $this->now_playing->engine_playback_id) {
                $this->now_playing->playback = $position + [
                    'sample_rate' => $snapshot['sample_rate'], 'observed_at_ms' => $snapshot['observed_at_ms'],
                ];
            }
        }
    }

    /**
     * Update any variable items in the feed.
     */
    public function update(): void
    {
        $this->now_playing?->recalculate();
    }

    public function withResolvedUrls(?UriInterface $base = null): static
    {
        $copier = new DeepCopy();

        $copier->addFilter(
            new ReplaceFilter(
                fn(ResolvableUrl $url) => new ResolvableUrl($url->resolveUrl($base)),
            ),
            new PropertyTypeMatcher(ResolvableUrl::class)
        );

        return $copier->copy($this);
    }
}
