<?php

declare(strict_types=1);

namespace App\Sync\Task;

use App\Entity\Enums\StorageLocationTypes;
use App\Entity\Repository\StationMediaRepository;
use App\Entity\Repository\StorageLocationRepository;
use App\Entity\Repository\UnprocessableMediaRepository;
use App\Entity\StationMedia;
use App\Entity\StorageLocation;
use App\Entity\UnprocessableMedia;
use App\Flysystem\Attributes\FileAttributes;
use App\Flysystem\ExtendedFilesystemInterface;
use App\Flysystem\StationFilesystems;
use App\Media\MimeType;
use App\Message\AddNewMediaMessage;
use App\Message\ProcessCoverArtMessage;
use App\Message\ReprocessMediaMessage;
use App\Radio\Quota;
use App\Utilities\Types;
use Brick\Math\BigInteger;
use Doctrine\ORM\AbstractQuery;
use League\Flysystem\FilesystemException;
use League\Flysystem\StorageAttributes;
use Symfony\Component\Filesystem\Path;
use Symfony\Component\Messenger\MessageBus;

/**
 * @phpstan-type MediaSyncStats array{
 *  total_size: string,
 *  total_files: int,
 *  unchanged: int,
 *  updated: int,
 *  created: int,
 *  deleted: int,
 *  cover_art: int,
 *  not_processable: int,
 * }
 */
final class CheckMediaTask extends AbstractTask
{
    public function __construct(
        private readonly StationMediaRepository $mediaRepo,
        private readonly UnprocessableMediaRepository $unprocessableMediaRepo,
        private readonly StorageLocationRepository $storageLocationRepo,
        private readonly MessageBus $messageBus
    ) {
    }

    public static function getSchedulePattern(): string
    {
        return '1-59/5 * * * *';
    }

    public static function isLongTask(): bool
    {
        return true;
    }

    public function run(bool $force = false): void
    {
        // Preserve pending and in-flight work across periodic inventories.
        // Replacing the Redis stream here invalidates active acknowledgements.

        // Process for each storage location.
        $storageLocations = $this->iterateStorageLocations(StorageLocationTypes::StationMedia);

        foreach ($storageLocations as $storageLocation) {
            $this->logger->info(
                sprintf(
                    'Processing media for storage location %s...',
                    $storageLocation
                )
            );

            $this->importMusic(
                $storageLocation
            );
        }
    }

    /**
     * @return ?MediaSyncStats Null when the listing failed or the media cleanup was skipped
     */
    public function importMusic(
        StorageLocation $storageLocation,
        bool $allowEmptyStorage = false
    ): ?array {
        $stats = [
            'total_size' => '0',
            'total_files' => 0,
            'unchanged' => 0,
            'updated' => 0,
            'created' => 0,
            'deleted' => 0,
            'cover_art' => 0,
            'not_processable' => 0,
        ];

        $totalSize = BigInteger::zero();
        $musicFiles = [];
        $coverFiles = [];

        try {
            $fs = $this->storageLocationRepo->getAdapter($storageLocation)->getFilesystem();

            $fsIterator = $fs->listContents('/', true)->filter(
                fn(StorageAttributes $attrs) => $attrs->isFile() && !StationFilesystems::isDotFile($attrs->path())
            );

            /** @var FileAttributes $file */
            foreach ($fsIterator as $file) {
                // Metadata failures must abort this inventory too: unreadable media
                // must not be interpreted as deleted when other files remain visible.
                $size = $file->fileSize();
                $totalSize = $totalSize->plus($size);

                if ($size === 0) {
                    continue;
                }

                if (MimeType::isPathProcessable($file->path())) {
                    $pathHash = md5($file->path());
                    $musicFiles[$pathHash] = [
                        'observed_size' => $size,
                        StorageAttributes::ATTRIBUTE_PATH => $file->path(),
                        StorageAttributes::ATTRIBUTE_LAST_MODIFIED => $file->lastModified(),
                    ];
                } elseif (MimeType::isPathImage($file->path())) {
                    $stats['cover_art']++;

                    $dirHash = StationMedia::getFolderHashForPath($file->path());
                    $coverFiles[$dirHash] = [
                        StorageAttributes::ATTRIBUTE_PATH => $file->path(),
                        StorageAttributes::ATTRIBUTE_LAST_MODIFIED => $file->lastModified(),
                    ];
                } else {
                    $stats['not_processable']++;
                }
            }
        } catch (FilesystemException $exception) {
            $this->logger->error(
                sprintf('Flysystem Error for Storage Space %s', $storageLocation),
                [
                    'exception' => $exception,
                ]
            );
            return null;
        }

        if ($musicFiles === [] && $this->hasMedia($storageLocation)) {
            if (!$allowEmptyStorage) {
                $this->logger->warning(
                    sprintf(
                        <<<'TEXT'
                        Storage location "%s" shows no music files while media is still in DB. Skipping media cleanup.
                        Check that the storage is mounted and reachable.
                        If it was emptied on purpose, run the following command:
                        azuracast:media:sync <station> --allow-empty-storage
                        TEXT,
                        $storageLocation
                    )
                );
                return null;
            }

            $this->logger->notice(
                sprintf(
                    <<<'TEXT'
                    Storage location "%s" shows no music files.
                    Removing its media because an empty storage is allowed.
                    TEXT,
                    $storageLocation
                )
            );
        }

        try {
            $completeParents = $this->hasCompleteParents($storageLocation, $musicFiles, $fs, $allowEmptyStorage);
        } catch (FilesystemException $exception) {
            $this->logger->error(
                'Storage changed during synchronization; catalogue retained.',
                ['exception' => $exception]
            );
            return null;
        }
        if (!$completeParents) {
            $this->logger->warning(
                'Media synchronization is incomplete: a directory is unexpectedly empty or observed media '
                . 'changed during the scan. Catalogue retained; verify nested mounts or explicitly accept '
                . 'intentional empty storage.'
            );
            return null;
        }

        try {
            $this->processCoverArt($storageLocation, $fs, $coverFiles);
        } catch (FilesystemException $exception) {
            $this->logger->error(
                sprintf('Flysystem Error for Storage Space %s; skipping media cleanup.', $storageLocation),
                ['exception' => $exception]
            );
            return null;
        }

        $storageLocation->storageUsed = $totalSize;
        $this->em->persist($storageLocation);
        $this->em->flush();

        $stats['total_size'] = $totalSize . ' (' . Quota::getReadableSize($totalSize) . ')';
        $stats['total_files'] = count($musicFiles);

        // Check queue for existing pending processing entries.
        try {
            $complete = $this->processExistingMediaRows($storageLocation, $musicFiles, $stats, $fs);
        } catch (FilesystemException $exception) {
            $this->logger->error(
                'Storage became unavailable during reconciliation; remaining catalogue retained.',
                ['exception' => $exception]
            );
            return null;
        }
        if (!$complete) {
            return null;
        }

        $storageLocation = $this->em->refetch($storageLocation);

        // Loop through currently unprocessable media.
        $this->processUnprocessableMediaRows($storageLocation, $musicFiles, $coverFiles, $stats);

        $storageLocation = $this->em->refetch($storageLocation);

        $this->processNewFiles($storageLocation, $musicFiles, $stats);

        $this->logger->debug(sprintf('Media processed for "%s".', $storageLocation), $stats);

        return $stats;
    }

    private function hasCompleteParents(
        StorageLocation $storageLocation,
        array $musicFiles,
        ExtendedFilesystemInterface $fs,
        bool $allowEmptyStorage
    ): bool {
        if ($fs->isLocal()) {
            $fs->getLocalPath('');
            clearstatcache();
            foreach ($musicFiles as $info) {
                if (
                    $fs->fileSize($info[StorageAttributes::ATTRIBUTE_PATH]) !== $info['observed_size']
                    || $fs->lastModified($info[StorageAttributes::ATTRIBUTE_PATH])
                        !== $info[StorageAttributes::ATTRIBUTE_LAST_MODIFIED]
                ) {
                    return false;
                }
            }
        }
        $visible = [];
        foreach ($musicFiles as $info) {
            $parent = dirname($info[StorageAttributes::ATTRIBUTE_PATH]);
            while (true) {
                $visible[$parent] = true;
                if ($parent === '.' || $parent === '/') {
                    break;
                }$parent = dirname($parent);
            }
        }
        $rows = $this->em->createQuery(
            'SELECT sm.path FROM App\Entity\StationMedia sm WHERE sm.storage_location = :storageLocation'
        )
            ->setParameter('storageLocation', $storageLocation)->toIterable([], AbstractQuery::HYDRATE_ARRAY);
        foreach ($rows as $row) {
            if (
                !isset($musicFiles[md5($row['path'])])
                && ($fs->fileExists($row['path'])
                    || (!$allowEmptyStorage && !isset($visible[dirname($row['path'])])
                        && $fs->directoryExists(dirname($row['path']))))
            ) {
                return false;
            }
        }
        return true;
    }

    private function hasMedia(StorageLocation $storageLocation): bool
    {
        return $this->em->getRepository(StationMedia::class)
            ->count(['storage_location' => $storageLocation]) > 0;
    }

    private function processCoverArt(
        StorageLocation $storageLocation,
        ExtendedFilesystemInterface $fs,
        array $coverFiles
    ): void {
        $fsIterator = $fs->listContents(StationFilesystems::DIR_FOLDER_COVERS, true)->filter(
            fn(StorageAttributes $attrs) => $attrs->isFile()
        );

        // Exhaust the lazy listing before deleting any existing cover files.
        /** @var FileAttributes $file */
        foreach (iterator_to_array($fsIterator) as $file) {
            $basename = Path::getFilenameWithoutExtension($file->path(), '.jpg');

            if (!isset($coverFiles[$basename])) {
                $fs->delete($file->path());
            } elseif ($file->lastModified() > $coverFiles[$basename][StorageAttributes::ATTRIBUTE_LAST_MODIFIED]) {
                unset($coverFiles[$basename]);
            }
        }

        foreach ($coverFiles as $folderHash => $coverFile) {
            $failed = $this->unprocessableMediaRepo->findByPath(
                $coverFile[StorageAttributes::ATTRIBUTE_PATH],
                $storageLocation
            );
            if (
                $failed !== null && !UnprocessableMedia::needsReprocessing(
                    $coverFile[StorageAttributes::ATTRIBUTE_LAST_MODIFIED],
                    $failed->mtime
                )
            ) {
                continue;
            }
            $message = new ProcessCoverArtMessage();
            $message->storage_location_id = $storageLocation->id;
            $message->path = $coverFile[StorageAttributes::ATTRIBUTE_PATH];
            $message->folder_hash = $folderHash;

            $this->messageBus->dispatch($message);
        }
    }

    /**
     * @param MediaSyncStats $stats
     * @param-out MediaSyncStats $stats
     */
    private function processExistingMediaRows(
        StorageLocation $storageLocation,
        array &$musicFiles,
        array &$stats,
        ExtendedFilesystemInterface $fs
    ): bool {
        $existingMediaQuery = $this->em->createQuery(
            <<<'DQL'
                SELECT sm.id, sm.path, sm.mtime, sm.unique_id
                FROM App\Entity\StationMedia sm
                WHERE sm.storage_location = :storageLocation
            DQL
        )->setParameter('storageLocation', $storageLocation);

        /** @var array<array-key, int|string> $mediaRow */
        foreach ($existingMediaQuery->toIterable([], AbstractQuery::HYDRATE_ARRAY) as $mediaRow) {
            // Check if media file still exists.
            $path = (string)$mediaRow['path'];
            $pathHash = md5($path);

            if (isset($musicFiles[$pathHash])) {
                $fileInfo = $musicFiles[$pathHash];
                $mtime = $fileInfo[StorageAttributes::ATTRIBUTE_LAST_MODIFIED] ?? 0;
                $mediaProcessedAt = Types::int($mediaRow['mtime']);

                if ($mtime > $mediaProcessedAt) {
                    $message = new ReprocessMediaMessage();
                    $message->storage_location_id = $storageLocation->id;
                    $message->media_id = (int)$mediaRow['id'];

                    $this->messageBus->dispatch($message);
                    $stats['updated']++;
                } else {
                    $stats['unchanged']++;
                }

                unset($musicFiles[$pathHash]);
            } else {
                if ($fs->fileExists($path)) {
                    $this->logger->warning(
                        'Media appeared after the inventory snapshot; catalogue retained and scan reported incomplete.',
                        ['path' => $path]
                    );
                    $this->em->clear();
                    return false;
                }
                $media = $this->em->find(StationMedia::class, $mediaRow['id']);
                if ($media instanceof StationMedia) {
                    $this->mediaRepo->remove($media);
                }

                $stats['deleted']++;
            }
        }

        $this->em->clear();
        return true;
    }

    /**
     * @param MediaSyncStats $stats
     * @param-out MediaSyncStats $stats
     */
    private function processUnprocessableMediaRows(
        StorageLocation $storageLocation,
        array &$musicFiles,
        array $coverFiles,
        array &$stats
    ): void {
        $coverPaths = array_flip(array_column($coverFiles, StorageAttributes::ATTRIBUTE_PATH));
        $unprocessableMediaQuery = $this->em->createQuery(
            <<<'DQL'
                SELECT upm.id, upm.path, upm.mtime
                FROM App\Entity\UnprocessableMedia upm
                WHERE upm.storage_location = :storageLocation
            DQL
        )->setParameter('storageLocation', $storageLocation);

        $unprocessableRecords = $unprocessableMediaQuery->toIterable([], AbstractQuery::HYDRATE_ARRAY);

        foreach ($unprocessableRecords as $unprocessableRow) {
            $pathHash = md5($unprocessableRow['path']);

            if (isset($musicFiles[$pathHash])) {
                $fileInfo = $musicFiles[$pathHash];
                $mtime = $fileInfo[StorageAttributes::ATTRIBUTE_LAST_MODIFIED] ?? 0;

                if (UnprocessableMedia::needsReprocessing($mtime, Types::int($unprocessableRow['mtime']))) {
                    $message = new AddNewMediaMessage();
                    $message->storage_location_id = $storageLocation->id;
                    $message->path = $unprocessableRow['path'];

                    $this->messageBus->dispatch($message);

                    $stats['updated']++;
                } else {
                    $stats['not_processable']++;
                }

                unset($musicFiles[$pathHash]);
            } elseif (!isset($coverPaths[$unprocessableRow['path']])) {
                $this->unprocessableMediaRepo->clearForPath($storageLocation, $unprocessableRow['path']);
            }
        }

        $this->em->clear();
    }

    /**
     * @param MediaSyncStats $stats
     * @param-out MediaSyncStats $stats
     */
    private function processNewFiles(
        StorageLocation $storageLocation,
        array $musicFiles,
        array &$stats
    ): void {
        foreach ($musicFiles as $newMusicFile) {
            $path = $newMusicFile[StorageAttributes::ATTRIBUTE_PATH];

            $message = new AddNewMediaMessage();
            $message->storage_location_id = $storageLocation->id;
            $message->path = $path;

            $this->messageBus->dispatch($message);

            $stats['created']++;
        }
    }
}
