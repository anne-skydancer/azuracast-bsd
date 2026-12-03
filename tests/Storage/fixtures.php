<?php

declare(strict_types=1);

// Deliberate application-boundary doubles. Production tasks, local filesystem,
// adapters, attributes and locked Flysystem/Brick dependencies are loaded unchanged.
// This harness is not Doctrine/database or HTTP integration qualification.
namespace App\Entity {
    class StorageLocation {
        public mixed $storageUsed;
        public function __construct(public int $id) { $this->storageUsed = \Brick\Math\BigInteger::of(777); }
        public function __toString(): string { return 'library-' . $this->id; }
    }
    class StationMedia {
        public function __construct(public int $id, public StorageLocation $location, public string $path) {}
        public static function getFolderHashForPath(string $path): string { return md5(dirname($path)); }
    }
    class UnprocessableMedia { public static function needsReprocessing(int $a, int $b): bool { return $a > $b; } }
    class Station {
        public array $playlists = [];
        public function __construct(public string $name, public StorageLocation $media_storage_location) {}
    }
    class StationPlaylist {
        public \StorageTest\Collection $folders;
        public \App\Entity\Enums\PlaylistSources $source;
        public string $name = 'playlist';
        public function __construct(public int $id) {
            $this->source = \App\Entity\Enums\PlaylistSources::Songs;
            $this->folders = new \StorageTest\Collection();
        }
    }
    class StationPlaylistFolder {
        public array $media_items = [];
        public function __construct(public string $path) {}
    }
}
namespace App\Entity\Repository {
    class StationMediaRepository {
        public function __construct(private \StorageTest\Catalog $catalog) {}
        public function remove(\App\Entity\StationMedia $media): void { $this->catalog->remove($media); }
    }
    class UnprocessableMediaRepository { public function clearForPath(mixed ...$args): void {} }
    class StorageLocationRepository {
        public array $filesystems = [];
        public function getAdapter(\App\Entity\StorageLocation $location): object {
            $fs = $this->filesystems[$location->id];
            if ($fs instanceof \Throwable) { throw $fs; }
            return new class($fs) {
                public function __construct(private object $fs) {}
                public function getFilesystem(): object { return $this->fs; }
            };
        }
    }
    class StationPlaylistFolderRepository {
        public function __construct(private \StorageTest\Catalog $catalog) {}
        public function getMediaIdsInFolder(\App\Entity\StorageLocation $location, string $path): array {
            $ids = [];
            foreach ($this->catalog->media as $media) {
                if ($media->location === $location && str_starts_with($media->path, $path . '/')) {
                    $ids[$media->id] = $media->id;
                }
            }
            return $ids;
        }
    }
    class StationPlaylistMediaRepository {
        public function getHighestSongWeight(mixed $playlist): int { return 0; }
        public function addMediaToPlaylist(mixed $media, mixed $playlist, mixed $weight, mixed $folder): void {
            $folder->media_items[] = (object)['media_id' => $media->id];
        }
    }
}
namespace App\Flysystem {
    class StationFilesystems {
        public const DIR_FOLDER_COVERS = '.covers';
        public function __construct(private \App\Entity\Repository\StorageLocationRepository $repository) {}
        public function getMediaFilesystem(\App\Entity\Station $station): ExtendedFilesystemInterface {
            return $this->repository->getAdapter($station->media_storage_location)->getFilesystem();
        }
        public static function isDotFile(string $path): bool {
            foreach (explode('/', $path) as $part) { if (str_starts_with($part, '.')) { return true; } }
            return false;
        }
    }
}
namespace App\MessageQueue {
    interface QueueManagerInterface { public function clearQueue(mixed $queue): void; }
    class QueueNames { public const Media = 'media'; public const SlowMedia = 'slow_media'; }
}
namespace Symfony\Component\Messenger {
    class MessageBus {
        public array $messages = [];
        public function dispatch(object $message): void { $this->messages[] = $message; }
    }
}
namespace Doctrine\ORM { class AbstractQuery { public const HYDRATE_ARRAY = 2; } }
namespace App\Sync\Task {
    abstract class AbstractTask {
        public \StorageTest\Catalog $em;
        public \StorageTest\Logger $logger;
        public array $locations = [];
        public array $stations = [];
        protected function iterateStorageLocations(mixed $type): iterable { return $this->locations; }
        protected function iterateStations(): iterable { return $this->stations; }
    }
}
namespace StorageTest {
    use App\Entity\StationMedia;
    use App\Entity\StorageLocation;

    class Collection extends \ArrayObject { public function __construct() { parent::__construct([]); } }
    class Logger {
        public array $records = [];
        public function __call(string $level, array $arguments): void { $this->records[] = [$level, ...$arguments]; }
        public function has(string $level): bool { return in_array($level, array_column($this->records, 0), true); }
    }
    class Catalog {
        public array $media = [];
        public array $links = [];
        public array $removed = [];
        public int $writes = 0;
        public function seed(StorageLocation $location, string $path): StationMedia {
            $id = count($this->media) + 1;
            return $this->media[$id] = new StationMedia($id, $location, $path);
        }
        public function remove(object $object): void {
            $this->removed[] = $object;
            if ($object instanceof StationMedia) {
                unset($this->media[$object->id]);
                $this->links = array_values(array_filter($this->links, fn($link) => $link['media'] !== $object->id));
            }
        }
        public function persist(object $object): void { $this->writes++; }
        public function flush(): void { $this->writes++; }
        public function clear(): void {}
        public function refetch(object $object): object { return $object; }
        public function find(string $class, int $id): ?object { return $this->media[$id] ?? null; }
        public function wrapInTransaction(callable $callback): mixed { return $callback(); }
        public function getRepository(string $class): object {
            return new class($this) {
                public function __construct(private Catalog $catalog) {}
                public function count(array $criteria): int {
                    return count(array_filter($this->catalog->media, fn($media) => $media->location === $criteria['storage_location']));
                }
            };
        }
        public function createQuery(string $dql): object {
            return new class($this, $dql) {
                private array $parameters = [];
                public function __construct(private Catalog $catalog, private string $dql) {}
                public function setParameter(string $key, mixed $value): self { $this->parameters[$key] = $value; return $this; }
                public function toIterable(mixed ...$args): iterable {
                    if (str_contains($this->dql, 'UnprocessableMedia')) { return []; }
                    $rows = [];
                    foreach ($this->catalog->media as $media) {
                        if ($media->location === $this->parameters['storageLocation']) {
                            $rows[] = ['id' => $media->id, 'path' => $media->path, 'mtime' => PHP_INT_MAX, 'unique_id' => 'id', 'size' => 4];
                        }
                    }
                    return $rows;
                }
                public function execute(): int { return 0; }
            };
        }
    }
    class Queue implements \App\MessageQueue\QueueManagerInterface { public function clearQueue(mixed $queue): void {} }
    class Fixture {
        public Catalog $catalog;
        public \App\Entity\Repository\StorageLocationRepository $repository;
        public \App\Sync\Task\CheckMediaTask $mediaTask;
        public \App\Sync\Task\CheckFolderPlaylistsTask $folderTask;
        public function __construct() {
            $this->catalog = new Catalog();
            $this->repository = new \App\Entity\Repository\StorageLocationRepository();
            $bus = new \Symfony\Component\Messenger\MessageBus();
            $this->mediaTask = new \App\Sync\Task\CheckMediaTask(
                new \App\Entity\Repository\StationMediaRepository($this->catalog),
                new \App\Entity\Repository\UnprocessableMediaRepository(),
                $this->repository, $bus, new Queue()
            );
            $folderArguments = [
                new \App\Entity\Repository\StationPlaylistFolderRepository($this->catalog),
                new \App\Entity\Repository\StationPlaylistMediaRepository(),
                new \App\Flysystem\StationFilesystems($this->repository),
            ];
            $constructor = new \ReflectionClass(\App\Sync\Task\CheckFolderPlaylistsTask::class);
            if ($constructor->getConstructor()->getNumberOfParameters() === 4) {
                $folderArguments[] = $bus;
            }
            $this->folderTask = $constructor->newInstanceArgs($folderArguments);
            foreach ([$this->mediaTask, $this->folderTask] as $task) {
                $task->em = $this->catalog;
                $task->logger = new Logger();
            }
        }
        public function location(int $id, string $path): StorageLocation {
            $location = new StorageLocation($id);
            $this->repository->filesystems[$id] = new \App\Flysystem\LocalFilesystem(new \App\Flysystem\Adapter\LocalFilesystemAdapter($path));
            $this->mediaTask->locations[] = $location;
            return $location;
        }
        public function station(string $name, StorageLocation $location): array {
            $station = new \App\Entity\Station($name, $location);
            $playlist = new \App\Entity\StationPlaylist(count($this->folderTask->stations) + 1);
            $folder = new \App\Entity\StationPlaylistFolder('music');
            $playlist->folders->append($folder);
            $station->playlists[] = $playlist;
            $this->folderTask->stations[] = $station;
            return [$station, $folder];
        }
    }
}
