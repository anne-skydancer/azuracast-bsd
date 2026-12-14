<?php

declare(strict_types=1);

namespace App\Flysystem\Adapter;

use App\Flysystem\Attributes\DirectoryAttributes;
use App\Flysystem\Attributes\FileAttributes;
use App\Flysystem\LocalFilesystem;
use App\Flysystem\LocalStorageGuard;
use App\Flysystem\StagingFiles;
use DirectoryIterator;
use FilesystemIterator;
use League\Flysystem\Config;
use League\Flysystem\Local\LocalFilesystemAdapter as LeagueLocalFilesystemAdapter;
use League\Flysystem\PathPrefixer;
use League\Flysystem\StorageAttributes;
use League\Flysystem\SymbolicLinkEncountered;
use League\Flysystem\UnableToCopyFile;
use League\Flysystem\UnableToListContents;
use League\Flysystem\UnableToRetrieveMetadata;
use League\Flysystem\UnixVisibility\PortableVisibilityConverter;
use League\Flysystem\UnixVisibility\VisibilityConverter;
use League\MimeTypeDetection\MimeTypeDetector;
use RecursiveDirectoryIterator;
use RecursiveIteratorIterator;
use RuntimeException;
use SplFileInfo;
use Throwable;

final class LocalFilesystemAdapter extends LeagueLocalFilesystemAdapter implements LocalAdapterInterface
{
    private readonly PathPrefixer $pathPrefixer;

    private readonly VisibilityConverter $visibility;

    public function __construct(
        string $location,
        ?VisibilityConverter $visibility = null,
        int $writeFlags = LOCK_EX,
        private readonly int $linkHandling = self::DISALLOW_LINKS,
        ?MimeTypeDetector $mimeTypeDetector = null,
        private readonly string $requiredMounts = ''
    ) {
        $this->pathPrefixer = new PathPrefixer($location, DIRECTORY_SEPARATOR);

        $this->visibility = $visibility ?: new PortableVisibilityConverter();

        parent::__construct($location, $visibility, $writeFlags, $linkHandling, $mimeTypeDetector);
    }

    public function getLocalPath(string $path): string
    {
        $this->checkMounts();
        return $this->pathPrefixer->prefixPath($path);
    }

    /** @inheritDoc */
    public function listContents(string $path, bool $deep): iterable
    {
        $location = $this->pathPrefixer->prefixPath($path);

        try {
            $this->checkMounts();
            clearstatcache(true, $location);
            $identity = @stat($location);
            if (!is_dir($location)) {
                // An absent optional subdirectory (e.g. .covers) is normal. The
                // storage root itself must be present before any cleanup is safe.
                if (trim($path, '/') === '') {
                    throw new RuntimeException('Storage root is missing');
                }
                return;
            }

            /** @var iterable<SplFileInfo> $iterator */
            $iterator = $deep
                ? new RecursiveIteratorIterator(
                    new RecursiveDirectoryIterator($location, FilesystemIterator::SKIP_DOTS),
                    RecursiveIteratorIterator::SELF_FIRST
                )
                : new DirectoryIterator($location);

            foreach ($iterator as $fileInfo) {
                if ($fileInfo->getFilename() === '.' || $fileInfo->getFilename() === '..') {
                    continue;
                }
                if (!$fileInfo->isReadable()) {
                    throw new RuntimeException('Unreadable entry: ' . $fileInfo->getPathname());
                }

                $item = $this->mapFileInfo($fileInfo);
                if ($item !== false) {
                    yield $item;
                }
            }
            $this->checkMounts();
            clearstatcache(true, $location);
            $after = @stat($location);
            if (
                $identity !== false
                && ($after === false || $identity['dev'] !== $after['dev'] || $identity['ino'] !== $after['ino'])
            ) {
                throw new RuntimeException('Storage directory changed during enumeration');
            }
        } catch (Throwable $exception) {
            throw UnableToListContents::atLocation($path, $deep, $exception);
        }
    }

    public function getMetadata(string $path): StorageAttributes
    {
        $this->checkMounts();
        $location = $this->pathPrefixer->prefixPath($path);

        if (!file_exists($location)) {
            throw UnableToRetrieveMetadata::create($location, 'metadata', 'File not found');
        }

        $return = $this->mapFileInfo(new SplFileInfo($location));
        if ($return === false) {
            throw UnableToRetrieveMetadata::create($location, 'metadata', 'Invalid file');
        }

        return $return;
    }

    private function mapFileInfo(SplFileInfo $fileInfo): StorageAttributes|false
    {
        $pathName = $fileInfo->getPathname();

        if ($fileInfo->isLink()) {
            if ($this->linkHandling & self::SKIP_LINKS) {
                return false;
            }

            throw SymbolicLinkEncountered::atLocation($pathName);
        }

        $path = $this->pathPrefixer->stripPrefix($pathName);
        $lastModified = $fileInfo->getMTime();
        $isDirectory = $fileInfo->isDir();
        $permissions = (int)octdec(substr(sprintf('%o', $fileInfo->getPerms()), -4));
        $visibility = $isDirectory
            ? $this->visibility->inverseForDirectory($permissions)
            : $this->visibility->inverseForFile($permissions);

        return $isDirectory
            ? new DirectoryAttributes(
                str_replace('\\', '/', $path),
                $visibility,
                $lastModified
            ) : new FileAttributes(
                str_replace('\\', '/', $path),
                $fileInfo->getSize(),
                $visibility,
                $lastModified,
                fn() => $this->mimeType($path)->mimeType()
            );
    }

    /** @inheritDoc */
    public function upload(string $localPath, string $to): void
    {
        $destPath = $this->getLocalPath($to);

        $this->ensureDirectoryExists(
            dirname($destPath),
            $this->visibility->defaultForDirectories()
        );

        $this->copyComplete($localPath, $destPath);
    }

    /** @inheritDoc */
    public function download(string $from, string $localPath): void
    {
        $sourcePath = $this->getLocalPath($from);

        $this->ensureDirectoryExists(
            dirname($localPath),
            $this->visibility->defaultForDirectories()
        );

        $this->copyComplete($sourcePath, $localPath);
    }

    private function copyComplete(string $source, string $destination): void
    {
        $staged = null;
        try {
            $sourceFs = new LocalFilesystem(new self(dirname($source)));
            $staged = (new StagingFiles(dirname($destination), allowEmpty: true))
                ->receive($sourceFs, basename($source));
            $this->checkMounts();
            $mode = is_file($destination) ? (fileperms($destination) & 0777) : (0666 & ~umask());
            if (!chmod($staged, $mode)) {
                throw new RuntimeException('Cannot preserve local file permissions');
            }
            if (!@rename($staged, $destination)) {
                throw new RuntimeException('Atomic local copy publication failed');
            }
        } catch (Throwable $error) {
            throw UnableToCopyFile::fromLocationTo($source, $destination, $error);
        } finally {
            if ($staged !== null && is_file($staged)) {
                unlink($staged);
            }
        }
    }

    private function checkMounts(): void
    {
        if (trim($this->requiredMounts) !== '') {
            (new LocalStorageGuard($this->pathPrefixer->prefixPath(''), $this->requiredMounts))->assertAvailable();
        }
    }
    public function fileExists(string $path): bool
    {
        $this->checkMounts();
        return parent::fileExists($path);
    }
    public function directoryExists(string $path): bool
    {
        $this->checkMounts();
        return parent::directoryExists($path);
    }
    public function read(string $path): string
    {
        $this->checkMounts();
        return parent::read($path);
    }
    public function readStream(string $path)
    {
        $this->checkMounts();
        return parent::readStream($path);
    }
    public function write(string $path, string $contents, Config $config): void
    {
        $this->checkMounts();
        parent::write($path, $contents, $config);
    }
    public function writeStream(string $path, $contents, Config $config): void
    {
        $this->checkMounts();
        parent::writeStream($path, $contents, $config);
    }
    public function delete(string $path): void
    {
        $this->checkMounts();
        parent::delete($path);
    }
    public function deleteDirectory(string $path): void
    {
        $this->checkMounts();
        parent::deleteDirectory($path);
    }
    public function createDirectory(string $path, Config $config): void
    {
        $this->checkMounts();
        parent::createDirectory($path, $config);
    }
    public function setVisibility(string $path, string $visibility): void
    {
        $this->checkMounts();
        parent::setVisibility($path, $visibility);
    }
    public function move(string $source, string $destination, Config $config): void
    {
        $this->checkMounts();
        parent::move($source, $destination, $config);
    }
    public function copy(string $source, string $destination, Config $config): void
    {
        $this->checkMounts();
        parent::copy($source, $destination, $config);
    }
}
