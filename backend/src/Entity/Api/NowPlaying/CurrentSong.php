<?php

declare(strict_types=1);

namespace App\Entity\Api\NowPlaying;

use App\Entity\SongHistory as SongHistoryEntity;
use OpenApi\Attributes as OA;

#[OA\Schema(
    schema: 'Api_NowPlaying_CurrentSong',
    required: ['*'],
    type: 'object'
)]
final class CurrentSong extends SongHistory
{
    #[OA\Property(
        description: 'Elapsed time of the song\'s playback since it started.',
        example: 25
    )]
    public int $elapsed = 0;

    /** @var array<string, mixed>|null Emitted-frame position, sampled at the engine. */
    #[OA\Property(type: 'object', additionalProperties: true)]
    public ?array $playback = null;

    #[OA\Property]
    public bool $timing_available = false;

    #[OA\Property(
        description: 'Remaining time in the song, in seconds.',
        example: 155
    )]
    public int $remaining = 0;

    /**
     * Update the "elapsed" and "remaining" timers based on the exact current second.
     */
    public function recalculate(): void
    {
        if ($this->native_timeline) {
            $this->timing_available = $this->playback !== null;
            if ($this->playback !== null) {
                if ($this->playback['duration_frames'] !== null) {
                    $this->duration = (int)ceil($this->playback['duration_frames'] / $this->playback['sample_rate']);
                }
                $this->song = clone $this->song;
                foreach (['title', 'artist'] as $field) {
                    if (isset($this->playback['metadata'][$field])) {
                        $this->song->{$field} = (string)$this->playback['metadata'][$field];
                    }
                }
                $this->song->text = implode(' - ', array_filter([$this->song->artist, $this->song->title]));
            }
            $this->elapsed = $this->playback === null ? 0
                : (int)floor($this->playback['position_frames'] / $this->playback['sample_rate']);
            $this->remaining = $this->playback === null || $this->playback['duration_frames'] === null ? 0
                : (int)ceil(max(0, $this->playback['duration_frames'] - $this->playback['position_frames'])
                    / $this->playback['sample_rate']);
            return;
        }
        $this->elapsed = time() + SongHistoryEntity::PLAYBACK_DELAY_SECONDS - $this->played_at;
        if ($this->elapsed < 0) {
            $this->elapsed = 0;
        }

        $this->remaining = 0;

        if ($this->duration !== 0) {
            if ($this->elapsed >= $this->duration) {
                $this->elapsed = $this->duration;
            } else {
                $this->remaining = $this->duration - $this->elapsed;
            }
        }
    }
}
